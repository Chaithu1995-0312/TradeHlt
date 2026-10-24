
============================== PACKET B-0220 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0220 (tier B) - root research.forensics:build_report
- Intended behaviour (spec):
  [research.forensics] (authority: src/research/forensics.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - forensics.py — Layer-6 root-cause analysis: WHY a behavior loses under intrabar truth.
  - Single-instrument, single-behavior forensic replay. For each detected signal it forward-walks the SAME future bars under both the governing `intrabar_fixed` model and the measure-only `close_only` optimistic bound, then attributes WHERE expectancy is destroyed (loss-mechanism ranking, intrabar-damage conversion matrix, clustering, concentration cuts).
  - EXPLANATION ONLY — no optimization, no new hypotheses, no promotion. `close_only` is a counterfactual instrument; the governing model remains `intrabar_fixed`. Isolated from the live spine (reuses CandleLoader + research primitives only).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): build_report -> aggregate -> _atr_quartile_key -> _expectancy_decomposition -> _intrabar_damage -> _pf -> _loss_mechanisms -> _opportunity_profile
- Called from: research.forensics:_bucket_stats, scripts.research.bnbusdt_forensics:main, scripts.research.phase_d_exit_grid:_run_population
KNOWN (already recorded - do NOT re-report these):
- F-039: The L3 dataset-integrity pre-flight is `backtest_v2`-only; every other CandleLoader path relies solely on the inline L1/L2 backstop

CODE (only these functions are under review; STUBS are context only)
### research.forensics:build_report  (src/research/forensics.py:385-396)
  385| def build_report(behaviors: dict[str, list[dict]], cfg: ResearchConfig) -> dict:
  386|     """Top-level forensic report across behaviors, with provenance."""
  387|     rep = {
  388|         "forensics_version": FORENSICS_VERSION,
  389|         "note": "close_only rows are the optimistic MEASURE-ONLY bound; intrabar_fixed governs.",
  390|         # tie_break=TIE_BREAK_PRODUCTION: forward_walk hardcodes the SL-first
  391|         # convention in both exit models (CH-measurement-basis-declaration).
  392|         **provenance_block(cfg.exit_model, cfg.round_trip_bps, tie_break=TIE_BREAK_PRODUCTION),
  393|         "config_sha256": cfg.sha256(),
  394|         "behaviors": {b: aggregate(b, recs, cfg) for b, recs in behaviors.items()},
  395|     }
  396|     return rep

### research.forensics:aggregate  (src/research/forensics.py:335-382)
  335| def aggregate(behavior: str, records: list[dict], cfg: ResearchConfig) -> dict:
  336|     """Build the forensic report for one behavior from its per-trade records."""
  337|     n = len(records)
  338|     net = [r["rr_net_intrabar"] for r in records]
  339|     atr_key = _atr_quartile_key(records)
  340|     return {
  341|         "behavior": behavior,
  342|         # ── PRIMARY (causal) ──
  343|         "expectancy_decomposition": _expectancy_decomposition(records),
  344|         "intrabar_damage": _intrabar_damage(records),
  345|         "loss_mechanisms": _loss_mechanisms(records),
  346|         "opportunity_profile": _opportunity_profile(records),
  347|         "consecutive_loss_clusters": _clusters(records, win=False),
  348|         "consecutive_win_clusters": _clusters(records, win=True),
  349|         "exit_reason_distribution": dict(Counter(r["outcome_intrabar"] for r in records)),
  350|         "trade_stats": {
  351|             "n": n,
  352|             "win_rate": round(sum(1 for r in net if r > 0) / n, 4) if n else 0.0,
  353|             "avg_rr": round(statistics.mean(net), 6) if n else 0.0,
  354|             "median_rr": round(statistics.median(net), 6) if n else 0.0,
  355|             "avg_duration": round(statistics.mean([r["duration"] for r in records]), 2) if n else 0.0,
  356|             "largest_win": round(max(net), 4) if n else 0.0,
  357|             "largest_loss": round(min(net), 4) if n else 0.0,
  358|         },
  359|         "signal_stats": {
  360|             "n": n,
  361|             "long": sum(1 for r in records if r["direction"] == "long"),
  362|             "short": sum(1 for r in records if r["direction"] == "short"),
  363|             "by_month": dict(Counter(r["month"] for r in records)),
  364|             "by_hour": dict(Counter(r["hour"] for r in records)),
  365|             "by_dow": dict(Counter(r["dow"] for r in records)),
  366|         },
  367|         # ── SECONDARY (concentration cuts) ──
  368|         "hour_stats": _bucket_stats(records, lambda r: r["hour"]),
  369|         "day_of_week_stats": _bucket_stats(records, lambda r: r["dow"]),
  370|         "month_stats": _bucket_stats(records, lambda r: r["month"]),
  371|         "duration_stats": _bucket_stats(records, lambda r: r["duration"]),
  372|         "regime_stats": {
  373|             "atr_quartile": _bucket_stats(records, atr_key),
  374|             "trend_proxy": _bucket_stats(
  375|                 records, lambda r: "up" if r["trend_proxy"] > 0.1
  376|                 else "down" if r["trend_proxy"] < -0.1 else "flat"),
  377|         },
  378|         "damage_by_hour": _damage_by(records, lambda r: r["hour"]),
  379|         "damage_by_day_of_week": _damage_by(records, lambda r: r["dow"]),
  380|         "damage_by_month": _damage_by(records, lambda r: r["month"]),
  381|         "damage_by_atr_percentile": _damage_by(records, atr_key),
  382|     }

### research.forensics:_atr_quartile_key  (src/research/forensics.py:324-332)
  324| def _atr_quartile_key(records):
  325|     atrs = sorted(r["atr"] for r in records)
  326|     if not atrs:
  327|         return lambda r: "NA"
  328|     q = [atrs[int(len(atrs) * f)] for f in (0.25, 0.5, 0.75)]
  329|     def key(r):
  330|         a = r["atr"]
  331|         return "Q1" if a <= q[0] else "Q2" if a <= q[1] else "Q3" if a <= q[2] else "Q4"
  332|     return key

### research.forensics:_expectancy_decomposition  (src/research/forensics.py:144-163)
  144| def _expectancy_decomposition(records) -> dict:
  145|     net = [r["rr_net_intrabar"] for r in records]
  146|     gross = [r["rr_gross_intrabar"] for r in records]
  147|     n = len(net)
  148|     if n == 0:
  149|         return {"n": 0}
  150|     winners = [r for r in net if r > 0]
  151|     losers = [r for r in net if r <= 0]
  152|     wr = len(winners) / n
  153|     avg_w = statistics.mean(winners) if winners else 0.0
  154|     avg_l = statistics.mean([-r for r in losers]) if losers else 0.0
  155|     e_net = statistics.mean(net)
  156|     e_gross = statistics.mean(gross)
  157|     return {
  158|         "n": n, "win_rate": round(wr, 4),
  159|         "avg_winner_rr": round(avg_w, 4), "avg_loser_rr": round(avg_l, 4),
  160|         "expectancy_net": round(e_net, 6), "expectancy_gross": round(e_gross, 6),
  161|         "cost_drag_rr": round(e_gross - e_net, 6),
  162|         "identity_check": round(wr * avg_w - (1 - wr) * avg_l, 6),   # ≈ expectancy_net
  163|     }

### research.forensics:_intrabar_damage  (src/research/forensics.py:166-198)
  166| def _intrabar_damage(records) -> dict:
  167|     co = [r["rr_net_close_only"] for r in records]
  168|     ib = [r["rr_net_intrabar"] for r in records]
  169|     matrix = {"winner_to_loser": 0, "winner_to_smaller_winner": 0,
  170|               "unchanged": 0, "loser_to_loser": 0, "other": 0}
  171|     for r in records:
  172|         c, i = r["rr_net_close_only"], r["rr_net_intrabar"]
  173|         if abs(c - i) < _EPS:
  174|             matrix["unchanged"] += 1
  175|         elif c > 0 and i <= 0:
  176|             matrix["winner_to_loser"] += 1
  177|         elif c > 0 and 0 < i < c:
  178|             matrix["winner_to_smaller_winner"] += 1
  179|         elif c <= 0 and i <= 0:
  180|             matrix["loser_to_loser"] += 1
  181|         else:
  182|             matrix["other"] += 1
  183|     worst = sorted(records, key=lambda r: r["damage_rr"])[:50]
  184|     return {
  185|         "conversion_matrix": matrix,
  186|         "pf_close_only": _pf(co), "pf_intrabar": _pf(ib),
  187|         "expectancy_close_only": round(statistics.mean(co), 6) if co else 0.0,
  188|         "expectancy_intrabar": round(statistics.mean(ib), 6) if ib else 0.0,
  189|         "expectancy_delta": round((statistics.mean(ib) - statistics.mean(co)), 6) if ib else 0.0,
  190|         "same_bar_sl_tp_count": sum(
  191|             1 for r in records
  192|             if r["outcome_close_only"] == "TP_HIT" and r["outcome_intrabar"] == "SL_HIT"),
  193|         "worst_50_damage": [
  194|             {"trade_id": r["trade_id"], "timestamp": r["timestamp"],
  195|              "damage_rr": r["damage_rr"], "rr_net_close_only": r["rr_net_close_only"],
  196|              "rr_net_intrabar": r["rr_net_intrabar"], "damage_source": r["damage_source"]}
  197|             for r in worst],
  198|     }

### research.forensics:_pf  (src/research/forensics.py:136-141)
  136| def _pf(rrs: list[float]) -> float:
  137|     gw = sum(r for r in rrs if r > 0)
  138|     gl = -sum(r for r in rrs if r < 0)
  139|     if gl > 0:
  140|         return round(gw / gl, 4)
  141|     return float("inf") if gw > 0 else 0.0

### research.forensics:_loss_mechanisms  (src/research/forensics.py:201-221)
  201| def _loss_mechanisms(records) -> list[dict]:
  202|     losers = [r for r in records if r["rr_net_intrabar"] <= 0]
  203|     n_loss = len(losers)
  204|     total_loss_r = sum(r["rr_net_intrabar"] for r in losers)   # negative
  205|     by = defaultdict(list)
  206|     for r in losers:
  207|         by[r["damage_source"]].append(r["rr_net_intrabar"])
  208|     out = []
  209|     for name, rrs in by.items():
  210|         r_lost = sum(rrs)
  211|         out.append({
  212|             "name": name, "count": len(rrs),
  213|             "count_pct": round(100 * len(rrs) / n_loss, 2) if n_loss else 0.0,
  214|             "r_lost": round(r_lost, 4),
  215|             "r_lost_pct": round(100 * r_lost / total_loss_r, 2) if total_loss_r else 0.0,
  216|             "avg_r_per_trade": round(r_lost / len(rrs), 4),
  217|         })
  218|     out.sort(key=lambda d: d["r_lost_pct"], reverse=True)
  219|     for rank, d in enumerate(out, start=1):
  220|         d["mechanism_rank"] = rank
  221|     return out

### research.forensics:_opportunity_profile  (src/research/forensics.py:288-305)
  288| def _opportunity_profile(records) -> dict:
  289|     sl = [r for r in records if r["outcome_intrabar"] == "SL_HIT"]
  290|     return {
  291|         "overall": _opp_bundle(records),
  292|         "by_result": {
  293|             "winner": _opp_bundle([r for r in records if r["rr_net_intrabar"] > 0]),
  294|             "loser": _opp_bundle([r for r in records if r["rr_net_intrabar"] <= 0]),
  295|         },
  296|         "by_exit_reason": {
  297|             "sl_hit": _opp_bundle(sl),
  298|             "tp_hit": _opp_bundle([r for r in records if r["outcome_intrabar"] == "TP_HIT"]),
  299|             "timeout": _opp_bundle([r for r in records if r["outcome_intrabar"] == "TIMEOUT"]),
  300|             "sl_hit_long": _opp_bundle([r for r in sl if r["direction"] == "long"]),
  301|             "sl_hit_short": _opp_bundle([r for r in sl if r["direction"] == "short"]),
  302|             "sl_hit_fast": _opp_bundle([r for r in sl if r["duration"] < _FAST_SLOW_CANDLES]),
  303|             "sl_hit_slow": _opp_bundle([r for r in sl if r["duration"] >= _FAST_SLOW_CANDLES]),
  304|         },
  305|     }
STUBS (callees outside this flow - signature + first docstring line only)
- research.provenance:provenance_block  src/research/provenance.py:232  `def provenance_block(`  - Realism + cost-model + production-truth provenance (M4 adds qual/method versions).
- research.forensics:_clusters  src/research/forensics.py:224  `def _clusters(records, win: bool) -> dict:`
- research.forensics:_bucket_stats  src/research/forensics.py:308  `def _bucket_stats(records, key_fn) -> dict:`
- research.forensics:_damage_by  src/research/forensics.py:316  `def _damage_by(records, key_fn) -> dict:`
- research.forensics:_opp_bundle  src/research/forensics.py:256  `def _opp_bundle(records) -> dict:`  - Exit-agnostic opportunity metrics for a subset (the reusable Layer-2 leaf).

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.sha256[2]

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


============================== PACKET B-0221 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0221 (tier B) - root research.goal_alignment:attach_goal_reports
- Intended behaviour (spec):
  [research.goal_alignment] (authority: src/research/goal_alignment.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - goal_alignment.py ================================================================================ Research-loop G001 alignment (target-strategy-architecture.md §13 item6 / §14.D "Expectancy/PF/DD/trades-per-month vs G001 reported every candidate").
  - Generalizes the ad-hoc mapping already proven in `scripts/research/run_h_g001_001_sweep_veto.py` (`_metrics_dict` / `_goal_metrics_for_validator`) into a reusable module so every research driver can report the same gap-to-G001 the backtest side already does via `config_layer.goal_validator.GoalValidator` / `BacktestMetrics.distribution["goal_report"]`.
  - Unit-honesty (matches the established precedent, not a new convention): - `trades_per_month` requires an explicit observation window — EdgeReport carries a trade COUNT, not a corpus duration, so callers that know the corpus span (via `corpus_span_months`) pass it in; otherwise this criterion SKIPs rather than guessing a duration. - `avg_rr` has no faithful EdgeReport field; `expectancy_rr` (net mean R) is used as the same documented proxy the sweep-veto driver uses. - `max_drawdown_pct` is intentionally OMITTED: EdgeReport's `max_drawdown_rr` is a sequence-of-trades R-multiple drawdown, not an
  - This module is measure-only — it never gates a research run and never writes production config (§4 research/isolation invariant).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): attach_goal_reports
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### research.goal_alignment:attach_goal_reports  (src/research/goal_alignment.py:92-142)
   92| def attach_goal_reports(
   93|     run_result_dict: dict,
   94|     months_observed: Optional[float] = None,
   95|     spec: Optional[GoalSpec] = None,
   96| ) -> dict:
   97|     """Additively attach `goal_report` to `run_result_to_dict()`'s pooled + each
   98|     per_instrument entry, in place, and return it. `months_observed=None`
   99|     (the default) means every trades_per_month criterion reports SKIP — callers
  100|     that want it evaluated must supply the corpus span explicitly
  101|     (`corpus_span_months`), matching the "no silent guess" rule."""
  102|     goal_spec = spec or load_goal_spec()
  103| 
  104|     def _attach(edge_dict: dict) -> None:
  105|         # edge_dict is dataclasses.asdict(EdgeReport) — rebuild the minimal
  106|         # fields goal_report_for_edge needs rather than requiring the caller to
  107|         # keep the original EdgeReport object around.
  108|         require_all(
  109|             edge_dict,
  110|             ["hypothesis", "instruments", "n", "wins", "losses", "win_rate",
  111|              "profit_factor", "expectancy_rr", "mfe_p50", "mfe_p90", "mae_p50",
  112|              "mae_p90", "median_time_to_failure", "continuation_prob",
  113|              "max_drawdown_rr"],
  114|             section_name="edge_report",
  115|             consumer="attach_goal_reports",
  116|         )
  117|         fake = EdgeReport(
  118|             hypothesis=edge_dict["hypothesis"],
  119|             instruments=edge_dict["instruments"],
  120|             n=edge_dict["n"],
  121|             wins=edge_dict["wins"],
  122|             losses=edge_dict["losses"],
  123|             win_rate=edge_dict["win_rate"],
  124|             profit_factor=edge_dict["profit_factor"],
  125|             expectancy_rr=edge_dict["expectancy_rr"],
  126|             mfe_p50=edge_dict["mfe_p50"],
  127|             mfe_p90=edge_dict["mfe_p90"],
  128|             mae_p50=edge_dict["mae_p50"],
  129|             mae_p90=edge_dict["mae_p90"],
  130|             median_time_to_failure=edge_dict["median_time_to_failure"],
  131|             continuation_prob=edge_dict["continuation_prob"],
  132|             max_drawdown_rr=edge_dict["max_drawdown_rr"],
  133|         )
  134|         edge_dict["goal_report"] = goal_report_for_edge(fake, months_observed, goal_spec)
  135| 
  136|     if "pooled" in run_result_dict:
  137|         _attach(run_result_dict["pooled"])
  138|     per_instrument = run_result_dict.get("per_instrument")
  139|     if per_instrument:
  140|         for v in per_instrument.values():
  141|             _attach(v)
  142|     return run_result_dict
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.goal_schema:load_goal_spec  src/config_layer/goal_schema.py:139  `def load_goal_spec(version: Optional[str] = None) -> GoalSpec:`  - Load the active `goal` spec. FAIL-SOFT: a missing section returns a
- config_layer.strict_config:require_all  src/config_layer/strict_config.py:109  `def require_all(`  - Return ``{key: section[key]}`` for every key; raise once listing ALL absent keys.
- research.goal_alignment:goal_report_for_edge  src/research/goal_alignment.py:80  `def goal_report_for_edge(`  - The G001 gap block for one EdgeReport — same shape as the backtest side's

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
research.contracts.EdgeReport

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


============================== PACKET B-0222 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0222 (tier B) - root research.hypotheses.compression_box_straddle:CompressionBoxStraddle.__init__
- Intended behaviour (spec):
  [research.hypotheses.compression_box_straddle] (authority: src/research/hypotheses/compression_box_straddle.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - compression_box_straddle.py — Program-9 Stage-2 economic consumer (transition family).
  - The SOLE permitted Stage-2 consumer of Program 9 (pre-reg D7, docs/research/preregistration-program-9.md). F-040 proved the expansion forecast is real but a spot DIRECTIONAL consumer cannot express its long-volatility payoff. This hypothesis is the non-directional construction: on the FIRST bar of an M5 COMPRESSION run, arm a both-sided stop-entry straddle at the compression box edges — long stop above the box high, short stop below the box low, first touch wins, other side cancelled (OCO). Payoff ≈ long volatility: it profits iff the forecast expansion actually leaves the box, in either direc
  - It is genuinely NEW, not the falsified `compression_breakout`: * `compression_breakout` (Program 4b) requires the CURRENT bar to already break the box in a specific direction — a directional close-through entry (Stage-2 FAIL, F-040). * `compression_box_straddle` emits at the COMPRESSION bar itself with direction "oco"; the side is decided later, intrabar, by the first edge touch — no directional bet at detect time, and no lookahead (the fill is simulated by `forward_walk_oco`, D1–D3).
  - Flows through the IDENTICAL frozen machinery (forward_walk_oco delegates every filled straddle's exit to the unchanged forward_walk intrabar_fixed + CostModel + the M4 QualificationGate). Per the Authority Ladder it earns NO authority unless the gate PROMOTEs it. Pure, no-lookahead: detect() reads only `window`.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): CompressionBoxStraddle.__init__ -> CompressionBoxStraddle.detect [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### research.hypotheses.compression_box_straddle:CompressionBoxStraddle.__init__  (src/research/hypotheses/compression_box_straddle.py:48-55)
   48|     def __init__(self, compression_lookback: int = 5, sl_atr_mult: float = 1.0,
   49|                  tp_atr_mult: float = 2.0, atr_period: int = 14,
   50|                  encoder: CandleStateEncoder | None = None):
   51|         self.compression_lookback = compression_lookback
   52|         self.sl_atr_mult = sl_atr_mult
   53|         self.tp_atr_mult = tp_atr_mult
   54|         self.atr_period = atr_period
   55|         self.encoder = encoder or CandleStateEncoder(atr_period=atr_period)

### research.hypotheses.compression_box_straddle:CompressionBoxStraddle.detect  (src/research/hypotheses/compression_box_straddle.py:57-88)
   57|     def detect(self, window: Sequence, features: dict, ctx: dict) -> list[Signal]:
   58|         bars = list(window)
   59|         if len(bars) < self.compression_lookback + 2:
   60|             return []
   61|         a = atr(bars, self.atr_period)
   62|         if a <= 0:
   63|             return []
   64| 
   65|         # Precondition (pre-reg D4): the CURRENT bar is a COMPRESSION state AND the
   66|         # previous bar was NOT — fire only on the first bar of a compression run, so
   67|         # consecutive compression bars never arm overlapping straddles.
   68|         if self.encoder.encode(bars).vol != VOL_COMPRESSION:
   69|             return []
   70|         if self.encoder.encode(bars[:-1]).vol == VOL_COMPRESSION:
   71|             return []
   72| 
   73|         box = bars[-self.compression_lookback:]
   74|         box_high = max(float(b.high) for b in box)
   75|         box_low = min(float(b.low) for b in box)
   76|         if not box_high > box_low:
   77|             return []
   78|         bar = bars[-1]
   79| 
   80|         return [Signal(
   81|             instrument=require(ctx, "instrument", section_name="bar_context",
   82|                                consumer="CompressionBoxStraddle"), timestamp=bar.timestamp,
   83|             entry_index=bar.index, direction="oco",
   84|             entry=(box_high + box_low) / 2.0,   # telemetry only; real entry = touched edge
   85|             sl_atr_mult=self.sl_atr_mult, tp_atr_mult=self.tp_atr_mult, atr=a,
   86|             meta={"compression_lookback": self.compression_lookback,
   87|                   "box_high": round(box_high, 6), "box_low": round(box_low, 6)},
   88|         )]
STUBS (callees outside this flow - signature + first docstring line only)
- research.candle_state.encoder:CandleStateEncoder.__init__  src/research/candle_state/encoder.py:72  `def __init__(`
- research.indicators:atr  src/research/indicators.py:12  `def atr(window: Sequence, period: int = 14) -> float:`  - Average True Range over the last `period` bars of `window`.
- config_layer.strict_config:require  src/config_layer/strict_config.py:90  `def require(`  - Return ``section[key]``; raise ``ConfigKeyMissingError`` if the key is absent.

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
research.contracts.Signal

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


============================== PACKET B-0223 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0223 (tier B) - root research.hypotheses.compression_breakout:CompressionBreakout.__init__
- Intended behaviour (spec):
  [research.hypotheses.compression_breakout] (authority: src/research/hypotheses/compression_breakout.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - compression_breakout.py — Program-4b Stage-2 economic consumer (transition family).
  - The non-directional Stage-1 gate asks "does a compression state predict forward expansion?". This hypothesis is the ONLY thing that may convert a Stage-1 survivor into an economic claim: after a low-volatility COMPRESSION regime, take the FIRST range break in the break direction — the standard "energy stored → expansion leg" construction.
  - It is a genuinely NEW trigger, NOT the falsified `expansion_breakout`: * `expansion_breakout` fires when the CURRENT bar is itself a strong expansion bar closing beyond a lookback range (no regime precondition). * `compression_breakout` fires only when the bar BEFORE the break was a COMPRESSION state (a volatility-cycle precondition) and the current bar breaks the compression range.
  - It flows through the IDENTICAL frozen machinery (forward_walk intrabar_fixed + CostModel + the M4 QualificationGate) as every other hypothesis — promotion stays expectancy-first. Per the Authority Ladder it earns NO authority unless the gate PROMOTEs it. Pure, no-lookahead: detect() reads only `window`.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): CompressionBreakout.__init__ -> CompressionBreakout.detect [i]
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-040: The volatility-EXPANSION / compression→expansion TRANSITION channel (F-030's untested successor) is INFORMATIVE but NOT economically consuma

CODE (only these functions are under review; STUBS are context only)
### research.hypotheses.compression_breakout:CompressionBreakout.__init__  (src/research/hypotheses/compression_breakout.py:41-48)
   41|     def __init__(self, compression_lookback: int = 5, sl_atr_mult: float = 1.0,
   42|                  tp_atr_mult: float = 2.0, atr_period: int = 14,
   43|                  encoder: CandleStateEncoder | None = None):
   44|         self.compression_lookback = compression_lookback
   45|         self.sl_atr_mult = sl_atr_mult
   46|         self.tp_atr_mult = tp_atr_mult
   47|         self.atr_period = atr_period
   48|         self.encoder = encoder or CandleStateEncoder(atr_period=atr_period)

### research.hypotheses.compression_breakout:CompressionBreakout.detect  (src/research/hypotheses/compression_breakout.py:50-82)
   50|     def detect(self, window: Sequence, features: dict, ctx: dict) -> list[Signal]:
   51|         bars = list(window)
   52|         if len(bars) < self.compression_lookback + 2:
   53|             return []
   54|         a = atr(bars, self.atr_period)
   55|         if a <= 0:
   56|             return []
   57| 
   58|         setup = bars[:-1]                       # everything up to the bar before the break
   59|         # Precondition: the bar immediately before the break is a COMPRESSION state.
   60|         if self.encoder.encode(setup).vol != VOL_COMPRESSION:
   61|             return []
   62| 
   63|         comp = setup[-self.compression_lookback:]
   64|         comp_high = max(float(b.high) for b in comp)
   65|         comp_low = min(float(b.low) for b in comp)
   66|         bar = bars[-1]
   67| 
   68|         if float(bar.close) > comp_high:
   69|             direction = "long"
   70|         elif float(bar.close) < comp_low:
   71|             direction = "short"
   72|         else:
   73|             return []
   74| 
   75|         return [Signal(
   76|             instrument=require(ctx, "instrument", section_name="bar_context",
   77|                                consumer="CompressionBreakout"), timestamp=bar.timestamp,
   78|             entry_index=bar.index, direction=direction, entry=float(bar.close),
   79|             sl_atr_mult=self.sl_atr_mult, tp_atr_mult=self.tp_atr_mult, atr=a,
   80|             meta={"compression_lookback": self.compression_lookback,
   81|                   "comp_high": round(comp_high, 6), "comp_low": round(comp_low, 6)},
   82|         )]
STUBS (callees outside this flow - signature + first docstring line only)
- research.candle_state.encoder:CandleStateEncoder.__init__  src/research/candle_state/encoder.py:72  `def __init__(`
- research.indicators:atr  src/research/indicators.py:12  `def atr(window: Sequence, period: int = 14) -> float:`  - Average True Range over the last `period` bars of `window`.
- config_layer.strict_config:require  src/config_layer/strict_config.py:90  `def require(`  - Return ``section[key]``; raise ``ConfigKeyMissingError`` if the key is absent.

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
research.contracts.Signal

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


============================== PACKET B-0224 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0224 (tier B) - root research.hypotheses.expansion_breakout:ExpansionBreakout.__init__
- Intended behaviour (spec):
  [research.hypotheses.expansion_breakout] (authority: src/research/hypotheses/expansion_breakout.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - expansion_breakout.py — continuation behavior (hypothesis #1, NOT privileged).
  - A strong expansion bar that closes beyond the recent range is taken as a continuation signal in the bar's direction. This is just one plugin among many; it flows through the identical measurement/qualification machinery as every other behavior (incl. its opposite, mean_reversion).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): ExpansionBreakout.__init__ -> ExpansionBreakout.detect [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### research.hypotheses.expansion_breakout:ExpansionBreakout.__init__  (src/research/hypotheses/expansion_breakout.py:28-34)
   28|     def __init__(self, lookback: int = 5, body_ratio_min: float = 0.5,
   29|                  sl_atr_mult: float = 1.0, tp_atr_mult: float = 2.0, atr_period: int = 14):
   30|         self.lookback = lookback
   31|         self.body_ratio_min = body_ratio_min
   32|         self.sl_atr_mult = sl_atr_mult
   33|         self.tp_atr_mult = tp_atr_mult
   34|         self.atr_period = atr_period

### research.hypotheses.expansion_breakout:ExpansionBreakout.detect  (src/research/hypotheses/expansion_breakout.py:36-60)
   36|     def detect(self, window: Sequence, features: dict, ctx: dict) -> list[Signal]:
   37|         if len(window) < self.lookback + 2:
   38|             return []
   39|         bar = window[-1]
   40|         a = atr(window, self.atr_period)
   41|         if a <= 0:
   42|             return []
   43|         prior = window[-(self.lookback + 1):-1]
   44|         prior_high = max(float(b.high) for b in prior)
   45|         prior_low = min(float(b.low) for b in prior)
   46| 
   47|         if bar.is_bullish and bar.close > prior_high and bar.body_ratio >= self.body_ratio_min:
   48|             direction = "long"
   49|         elif (not bar.is_bullish) and bar.close < prior_low and bar.body_ratio >= self.body_ratio_min:
   50|             direction = "short"
   51|         else:
   52|             return []
   53| 
   54|         return [Signal(
   55|             instrument=require(ctx, "instrument", section_name="bar_context",
   56|                                consumer="ExpansionBreakout"), timestamp=bar.timestamp,
   57|             entry_index=bar.index, direction=direction, entry=float(bar.close),
   58|             sl_atr_mult=self.sl_atr_mult, tp_atr_mult=self.tp_atr_mult, atr=a,
   59|             meta={"body_ratio": round(bar.body_ratio, 4), "lookback": self.lookback},
   60|         )]
STUBS (callees outside this flow - signature + first docstring line only)
- research.indicators:atr  src/research/indicators.py:12  `def atr(window: Sequence, period: int = 14) -> float:`  - Average True Range over the last `period` bars of `window`.
- config_layer.strict_config:require  src/config_layer/strict_config.py:90  `def require(`  - Return ``section[key]``; raise ``ConfigKeyMissingError`` if the key is absent.

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
research.contracts.Signal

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


============================== PACKET B-0226 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0226 (tier B) - root research.hypotheses.market_shape_hypothesis:MarketShapeHypothesis.detect
- Intended behaviour (spec):
  [research.adapters.shape_signal_source] (authority: src/research/adapters/shape_signal_source.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - shape_signal_source.py — precompute MarketShape directional signals per bar (Program 11 / B1).
  - Like ProductionSpineSource: run the heavy FeaturePipeline + MarketShape classification ONCE per instrument and cache it, so the research `Hypothesis.detect()` is a pure O(1) index lookup that satisfies the no-lookahead / purity contract.
  - INDEX CONTRACT (load-bearing). The research runner assigns `c.index = i` = the 0-based CandleLoader stream position, and `detect()` looks up by that index. This source builds the FeaturePipeline input frame DIRECTLY FROM the same CandleLoader stream and carries `_pos` = stream position, so the join from a pipeline row (FeaturePipeline drops ~78 warmup rows + resets the index) back to the stream index is position-identical BY CONSTRUCTION — no timestamp parsing, no off-by-one.
  - Direction is the shape's DECLARED, non-fitted bias (frozen: Program 11 pre-registration §11a). Non-directional shapes (Compression, DoubleSweepTrap, UNNAMED) emit nothing.
  [research.hypotheses.market_shape_hypothesis] (authority: src/research/hypotheses/market_shape_hypothesis.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - market_shape_hypothesis.py — the semantic Market-Shape layer as a research Hypothesis (P11/B1).
  - Tests, on a CLEAN substrate, whether the directionally-named Market Shapes carry a directional edge net of cost through the UNCHANGED M4 gate — the fresh re-derivation of F-023/F-041B (never their premise). `detect()` is a PURE index lookup against `ShapeSignalSource` (one FeaturePipeline + classification pass), so it inspects only past+current bars and never re-runs the pipeline per window (same purity idiom as spine_hypothesis).
  - CONTAMINATION GUARDS (frozen by the pre-registration): * F-022: labels come only from the research forward_walk; `detect()` reads NO stream outcome field and FAIL-FASTS if any is injected into `features`/`ctx`. * F-051: shape features derive from causal (post-FC1-A) swings; PIT is proven by prefix-invariance in tests/test_shape_hypothesis_pit.py. * SL/TP geometry is config-authoritative (apply_signal_defaults=true) — the hypothesis SELECTS entries+direction only; the shape must earn its keep by SELECTION, not by a bespoke exit.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): MarketShapeHypothesis.detect -> MarketShapeHypothesis._ensure_source -> ShapeSignalSource.__init__
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### research.hypotheses.market_shape_hypothesis:MarketShapeHypothesis.detect  (src/research/hypotheses/market_shape_hypothesis.py:51-79)
   51|     def detect(self, window: Sequence, features: dict, ctx: dict) -> list[Signal]:
   52|         for k in _FORBIDDEN:                       # F-022 tripwire
   53|             if (features and k in features) or (ctx and k in ctx):
   54|                 raise ValueError(
   55|                     f"market_shape_hypothesis: forbidden stream field {k!r} in detect() inputs "
   56|                     "— outcomes must come only from forward_walk (F-022)")
   57|         if not window:
   58|             return []
   59|         bar = window[-1]
   60|         idx = getattr(bar, "index", None)
   61|         if idx is None:
   62|             return []
   63|         instrument = require(ctx, "instrument", section_name="bar_context",
   64|                              consumer="MarketShapeHypothesis")
   65|         direction = self._ensure_source().signals(instrument).get(idx)
   66|         if direction is None:
   67|             return []
   68| 
   69|         a = atr(window, self.atr_period)
   70|         if a <= 0:
   71|             a = 1.0
   72|         # sl/tp multiples are placeholders — the runner overwrites them from the config
   73|         # (apply_signal_defaults=true), so geometry is identical across all hypotheses/controls.
   74|         return [Signal(
   75|             instrument=instrument, timestamp=bar.timestamp, entry_index=idx,
   76|             direction=direction, entry=bar.close,
   77|             sl_atr_mult=1.0, tp_atr_mult=2.0, atr=a,
   78|             meta={"shape_direction": direction},
   79|         )]
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.strict_config:require  src/config_layer/strict_config.py:90  `def require(`  - Return ``section[key]``; raise ``ConfigKeyMissingError`` if the key is absent.
- research.indicators:atr  src/research/indicators.py:12  `def atr(window: Sequence, period: int = 14) -> float:`  - Average True Range over the last `period` bars of `window`.
TRIVIAL (omitted, <= 4 lines): MarketShapeHypothesis._ensure_source, ShapeSignalSource.__init__

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.signals[2], research.contracts.Signal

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

