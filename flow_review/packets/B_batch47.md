
============================== PACKET B-0391 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0391 (tier B) - root research.zone_mapping.build_corpus_zone_map:write_census_artifacts
- Intended behaviour (spec):
  [research.zone_mapping.build_corpus_zone_map] (authority: src/research/zone_mapping/build_corpus_zone_map.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Map every bar of a CSV corpus with HistoricalZoneMapper and compute zone census.
  - Research-only; no CRT / EngineRunner admission path.
  [research.zone_mapping.zone_census] (authority: src/research/zone_mapping/zone_census.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Zone geometry census — baseline description of market geometry from a bar map.
  - Metrics (per zone id, plus corpus-level summary): - n_bars / occupancy - coverage_pct - mean_cluster_score (confidence) - mean_dwell_length (persistence of consecutive same-zone runs) - transition matrix (dynamics: P[from→to] over consecutive bars)
  - Assignment rule (baseline): each bar is assigned to ``best_zone_id`` from HistoricalZoneMapper (argmax per-zone similarity), independent of pass/fail threshold. Separate ``passed`` stats are reported for threshold occupancy.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): write_census_artifacts -> census_to_markdown
- Called from: scripts.research.build_zone_census:main

CODE (only these functions are under review; STUBS are context only)
### research.zone_mapping.build_corpus_zone_map:write_census_artifacts  (src/research/zone_mapping/build_corpus_zone_map.py:112-130)
  112| def write_census_artifacts(
  113|     census: dict[str, Any],
  114|     out_dir: str | Path,
  115|     *,
  116|     stem: str = "zone_census",
  117|     write_markdown: bool = True,
  118| ) -> dict[str, Path]:
  119|     out = Path(out_dir)
  120|     out.mkdir(parents=True, exist_ok=True)
  121|     paths: dict[str, Path] = {}
  122|     jp = out / f"{stem}.json"
  123|     jp.write_text(json.dumps(census, indent=2), encoding="utf-8")
  124|     paths["json"] = jp
  125|     if write_markdown:
  126|         mp = out / f"{stem}.md"
  127|         title = f"Zone Geometry Census — {census.get('meta', {}).get('instrument', '')}"
  128|         mp.write_text(census_to_markdown(census, title=title.strip()), encoding="utf-8")
  129|         paths["md"] = mp
  130|     return paths

### research.zone_mapping.zone_census:census_to_markdown  (src/research/zone_mapping/zone_census.py:185-238)
  185| def census_to_markdown(census: Mapping[str, Any], *, title: str = "Zone Geometry Census") -> str:
  186|     """Human-readable baseline table."""
  187|     lines = [
  188|         f"# {title}",
  189|         "",
  190|         f"**Bars:** {census.get('n_bars')}  ·  "
  191|         f"**Passed threshold:** {census.get('n_bars_passed_threshold')} "
  192|         f"({census.get('passed_threshold_pct'):.2f}%)",
  193|         "",
  194|         f"Assignment: `{census.get('assignment_rule')}`",
  195|         "",
  196|         "## Per-zone metrics",
  197|         "",
  198|         "| Zone | n_bars | coverage_% | mean_cluster_score | mean_dwell | max_dwell | self_P | passed_bars |",
  199|         "|---|---:|---:|---:|---:|---:|---:|---:|",
  200|     ]
  201|     per = census.get("per_zone") or {}
  202|     for z in census.get("zone_ids") or []:
  203|         r = per.get(z) or {}
  204|         ms = r.get("mean_cluster_score")
  205|         md = r.get("mean_dwell_length")
  206|         lines.append(
  207|             "| {z} | {n} | {cov:.3f} | {ms} | {md} | {mx} | {sp:.3f} | {pb} |".format(
  208|                 z=z,
  209|                 n=r.get("n_bars", 0),
  210|                 cov=float(r.get("coverage_pct") or 0.0),
  211|                 ms=f"{ms:.4f}" if ms is not None else "—",
  212|                 md=f"{md:.2f}" if md is not None else "—",
  213|                 mx=r.get("max_dwell_length", 0),
  214|                 sp=float(r.get("self_transition_prob") or 0.0),
  215|                 pb=r.get("n_bars_passed_threshold", 0),
  216|             )
  217|         )
  218| 
  219|     lines.extend(
  220|         [
  221|             "",
  222|             "## Transition matrix (probabilities, rows=from, cols=to)",
  223|             "",
  224|         ]
  225|     )
  226|     order = census.get("transition_matrix", {}).get("order") or []
  227|     probs = census.get("transition_matrix", {}).get("probabilities") or []
  228|     if order and probs:
  229|         header = "| from \\ to | " + " | ".join(order) + " |"
  230|         sep = "|---|" + "|".join(["---:" for _ in order]) + "|"
  231|         lines.append(header)
  232|         lines.append(sep)
  233|         for i, z in enumerate(order):
  234|             row = probs[i] if i < len(probs) else []
  235|             cells = " | ".join(f"{float(p):.3f}" for p in row)
  236|             lines.append(f"| {z} | {cells} |")
  237|     lines.append("")
  238|     return "\n".join(lines)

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


============================== PACKET B-0392 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0392 (tier B) - root research.zone_mapping.collect_trade_opened_features:collect_xauusd_trade_opened_features
- Intended behaviour (spec):
  [research.zone_mapping.collect_trade_opened_features] (authority: src/research/zone_mapping/collect_trade_opened_features.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Collect TRADE_OPENED-shaped feature dicts from a real XAUUSD CRT path.
  - Research-only helper for P1a.5 corpus parity. Does not run EngineRunner. Builds the same feature map shape BacktestRunner builds at TRADE_OPENED (CANONICAL_FEATURES + OHLCV setdefault + direction).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): collect_xauusd_trade_opened_features -> _crt_config_from_prod
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### research.zone_mapping.collect_trade_opened_features:collect_xauusd_trade_opened_features  (src/research/zone_mapping/collect_trade_opened_features.py:85-239)
   85| def collect_xauusd_trade_opened_features(
   86|     *,
   87|     csv_path: str = "data/mt5/XAUUSD_M15.csv",
   88|     tail_rows: int = 0,
   89|     max_samples: int = 25,
   90|     warmup_candles: int = 50,
   91|     htf_candles_per_range: int = 96,
   92|     use_prod_crt_config: bool = False,
   93| ) -> list[TradeOpenedFeatureSample]:
   94|     """
   95|     Stream the Phase-1 XAUUSD corpus through FeaturePipeline + CRTEngine.
   96| 
   97|     Parameters
   98|     ----------
   99|     tail_rows
  100|         If > 0, only the last N CSV rows are used. 0 = full Phase-1 file.
  101|     use_prod_crt_config
  102|         When True, overlay production ``params`` scalars (stricter gates; often
  103|         fewer TRADE_OPENED). Default False = market-router CRTConfig (enough
  104|         opens on Phase-1 for parity sampling). Session windows always hardened.
  105| 
  106|     Returns up to ``max_samples`` TRADE_OPENED feature snapshots (ts-aligned).
  107|     """
  108|     from data_ingestion.corpus_store import load as corpus_load   # CH-corpus-ssot
  109| 
  110|     corpus = corpus_load(csv_path, "XAUUSD", sequence_check=False)
  111|     guarded = corpus.path
  112|     raw = corpus.frame()
  113|     raw.columns = [c.strip().lower() for c in raw.columns]
  114|     if "timestamp" not in raw.columns:
  115|         if "date" in raw.columns and "time" in raw.columns:
  116|             raw["timestamp"] = raw["date"].astype(str) + " " + raw["time"].astype(str)
  117|         elif "date" in raw.columns:
  118|             raw["timestamp"] = raw["date"]
  119|         else:
  120|             raise ValueError(f"No timestamp/date columns in {guarded}")
  121| 
  122|     if tail_rows > 0 and len(raw) > tail_rows:
  123|         raw = raw.tail(int(tail_rows)).reset_index(drop=True)
  124|     else:
  125|         raw = raw.reset_index(drop=True)
  126| 
  127|     pipeline = FeaturePipeline(raw)
  128|     enriched, feature_vectors = pipeline.run()
  129| 
  130|     from features.bar_feature_frame import BarFeatureFrame  # [EPIC-84 A3b]
  131|     _bar_frame = BarFeatureFrame.from_enriched(enriched, feature_vectors)
  132|     ts_series = pd.to_datetime(enriched["timestamp"])
  133|     ts_to_idx = {
  134|         ts_series.iloc[i].strftime("%Y-%m-%d %H:%M:%S"): i
  135|         for i in range(len(ts_series))
  136|     }
  137| 
  138|     candles: list[Candle] = []
  139|     for _, row in raw.iterrows():
  140|         ts = pd.to_datetime(row["timestamp"]).to_pydatetime()
  141|         if getattr(ts, "tzinfo", None) is not None:
  142|             ts = ts.replace(tzinfo=None)
  143|         if not isinstance(ts, datetime):
  144|             ts = datetime.fromisoformat(str(ts))
  145|         candles.append(
  146|             Candle(
  147|                 timestamp=ts,
  148|                 open=float(row["open"]),
  149|                 high=float(row["high"]),
  150|                 low=float(row["low"]),
  151|                 close=float(row["close"]),
  152|                 volume=float(row["volume"]) if "volume" in row and pd.notna(row["volume"]) else 0.0,
  153|             )
  154|         )
  155| 
  156|     if use_prod_crt_config:
  157|         crt_cfg = _crt_config_from_prod("XAUUSD")
  158|     else:
  159|         crt_cfg = _harden_crt_config(ConfigBuilder.from_production("XAUUSD"))
  160| 
  161|     engine = CRTEngine.from_production(crt_cfg)
  162|     htf = HTFBuilder(htf_candles_per_range, "XAUUSD")
  163| 
  164|     samples: list[TradeOpenedFeatureSample] = []
  165|     initialised = False
  166|     candle_idx = 0
  167|     prev_htf_id = ""
  168|     htf_remaining = htf_candles_per_range
  169| 
  170|     for candle in candles:
  171|         candle_idx += 1
  172|         htf.push(candle)
  173|         if htf.current_htf_id != prev_htf_id:
  174|             prev_htf_id = htf.current_htf_id
  175|             htf_remaining = htf_candles_per_range - 1
  176|         else:
  177|             htf_remaining = max(0, htf_remaining - 1)
  178|         engine.state.htf_remaining_candles = htf_remaining
  179|         engine.state.htf_window_candles = htf_candles_per_range   # CH-timeframe-ssot-v2
  180| 
  181|         if candle_idx < warmup_candles:
  182|             continue
  183| 
  184|         if not initialised:
  185|             seed = htf.seed_candles()
  186|             if seed:
  187|                 engine.initialise_range(seed, htf.current_htf_id, "OFF_SESSION")
  188|                 initialised = True
  189|             continue
  190| 
  191|         result = engine.process_candle(candle, htf.current_htf_id,
  192|                                        bar_features=_bar_frame.for_candle(candle))
  193|         if (
  194|             "action" not in result
  195|             or "TRADE_OPENED" not in str(result["action"])
  196|             or engine.state.active_trade is None
  197|         ):
  198|             continue
  199| 
  200|         ts_key = candle.timestamp.strftime("%Y-%m-%d %H:%M:%S")
  201|         fv_idx = ts_to_idx.get(ts_key, -1)
  202|         if fv_idx < 0:
  203|             continue
  204| 
  205|         vec = feature_vectors[fv_idx]
  206|         if hasattr(vec, "tolist"):
  207|             vec = vec.tolist()
  208|         feat_map = {name: float(vec[i]) for i, name in enumerate(CANONICAL_FEATURES)}
  209|         feat_map.setdefault("close", candle.close)
  210|         feat_map.setdefault("high", candle.high)
  211|         feat_map.setdefault("low", candle.low)
  212|         feat_map.setdefault("open", candle.open)
  213|         feat_map.setdefault("volume", candle.volume)
  214|         feat_map.setdefault("timestamp", ts_key)
  215|         feat_map["_data_integrity"] = "real"
  216| 
  217|         direction = None
  218|         crt_dir = engine.state.direction
  219|         if crt_dir is not None:
  220|             try:
  221|                 direction = int(crt_dir.value if hasattr(crt_dir, "value") else crt_dir)
  222|                 feat_map["direction"] = direction
  223|                 feat_map["signal_dir"] = direction
  224|                 feat_map["trade_direction"] = direction
  225|             except Exception:
  226|                 direction = None
  227| 
  228|         samples.append(
  229|             TradeOpenedFeatureSample(
  230|                 timestamp=ts_key,
  231|                 candle_index=candle_idx,
  232|                 features=feat_map,
  233|                 direction=direction,
  234|             )
  235|         )
  236|         if len(samples) >= max_samples:
  237|             break
  238| 
  239|     return samples

### research.zone_mapping.collect_trade_opened_features:_crt_config_from_prod  (src/research/zone_mapping/collect_trade_opened_features.py:73-82)
   73| def _crt_config_from_prod(instrument: str = "XAUUSD"):
   74|     """Build CRTConfig with production scalar detection knobs from ``params`` only.
   75| 
   76|     Does NOT bulk-apply ``crt_engine`` JSON — session_windows / weight tuples from raw
   77|     JSON can leave string times and break ``start <= t <= end`` comparisons.
   78|     """
   79|     # EPIC-84 (no defaults): the full production config (crt_engine + params, coerced by the
   80|     # loader), not "router base + params" whose other fields came from CRTConfig code defaults.
   81|     base = ConfigBuilder.from_production(instrument)
   82|     return _harden_crt_config(base)
STUBS (callees outside this flow - signature + first docstring line only)
- data_ingestion.corpus_store:load  src/data_ingestion/corpus_store.py:707  `def load(`  - Return THE authoritative corpus for `path` (see the block comment above).
- features.feature_pipeline:FeaturePipeline.__init__  src/features/feature_pipeline.py:443  `def __init__(`
- research.zone_mapping.collect_trade_opened_features:_harden_crt_config  src/research/zone_mapping/collect_trade_opened_features.py:61  `def _harden_crt_config(cfg):`  - Return CRTConfig with normalized session_windows (and uppercase allowed_sessions).
- runtime.crt_bar_driver:HTFBuilder.__init__  src/runtime/crt_bar_driver.py:42  `def __init__(self, candles_per_htf: int, instrument: str = "UNKNOWN", *,`
- features.bar_feature_frame:BarFeatureFrame.from_enriched  src/features/bar_feature_frame.py:37  `def from_enriched(cls, enriched_df, feature_vectors) -> "BarFeatureFrame":`  - From FeaturePipeline.run()'s (enriched_df, feature_vectors) pair.
- runtime.crt_bar_driver:HTFBuilder.seed_candles  src/runtime/crt_bar_driver.py:115  `def seed_candles(self) -> list[Candle]:`
- config_layer.crt_engine_v2:CRTEngine.initialise_range  src/config_layer/crt_engine_v2.py:3252  `def initialise_range(`
- config_layer.crt_engine_v2:CRTEngine.process_candle  src/config_layer/crt_engine_v2.py:3657  `def process_candle(`  - `parent_state`: ParentCRTTrack.bias (C3 direction or NONE).
- features.bar_feature_frame:BarFeatureFrame.for_candle  src/features/bar_feature_frame.py:104  `def for_candle(self, candle) -> Optional[dict]:`  - The engine's `bar_features` for this candle (None = no feature row for the bar).

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.frame[2], ?.from_production[2], ?.push[6], config_layer.crt_engine_v2.Candle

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


============================== PACKET B-0393 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0393 (tier B) - root research.zone_mapping.crt_zone_crosstab:compute_crt_zone_crosstab
- Intended behaviour (spec):
  [research.zone_mapping.crt_zone_crosstab] (authority: src/research/zone_mapping/crt_zone_crosstab.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - CRT State × Zone cross-tabulation — relevance of geometry to CRT structure.
  - Streams Phase-1 (or any) OHLCV through FeaturePipeline + CRTEngine + HistoricalZoneMapper on the same bars, then builds:
  - - count matrix: state × zone - P(zone | state) and P(state | zone) - concentration / lift vs marginal zone occupancy - zone-entry events: CRT state distribution when best_zone_id changes into Z - CRT state-entry events: zone distribution when CRT state changes into S
  - Research-only. No admission authority.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): compute_crt_zone_crosstab -> _ordered_union -> crosstab_to_markdown [i]
- Called from: scripts.research.build_crt_zone_crosstab:main

CODE (only these functions are under review; STUBS are context only)
### research.zone_mapping.crt_zone_crosstab:compute_crt_zone_crosstab  (src/research/zone_mapping/crt_zone_crosstab.py:202-360)
  202| def compute_crt_zone_crosstab(
  203|     labels: list[BarJointLabel],
  204|     *,
  205|     registry_zone_ids: Optional[list[str]] = None,
  206| ) -> dict[str, Any]:
  207|     """Build count matrices, conditionals, lift, and entry-event tables."""
  208|     n = len(labels)
  209|     states_seen = {lab.crt_state for lab in labels}
  210|     zones_seen = {lab.zone_id for lab in labels}
  211|     if registry_zone_ids:
  212|         zones_seen |= set(registry_zone_ids)
  213|     states = _ordered_union(CRT_STATE_ORDER, states_seen)
  214|     zones = _ordered_union(list(registry_zone_ids or []), zones_seen)
  215|     if OUTSIDE in zones_seen and OUTSIDE not in zones:
  216|         zones.append(OUTSIDE)
  217| 
  218|     # Counts
  219|     joint = Counter((lab.crt_state, lab.zone_id) for lab in labels)
  220|     state_marg = Counter(lab.crt_state for lab in labels)
  221|     zone_marg = Counter(lab.zone_id for lab in labels)
  222| 
  223|     count_matrix = [
  224|         [int(joint.get((s, z), 0)) for z in zones] for s in states
  225|     ]
  226| 
  227|     # P(zone | state)
  228|     p_zone_given_state: dict[str, dict[str, float]] = {}
  229|     for s in states:
  230|         tot = state_marg.get(s, 0)
  231|         p_zone_given_state[s] = {
  232|             z: (float(joint.get((s, z), 0)) / tot if tot > 0 else 0.0) for z in zones
  233|         }
  234| 
  235|     # P(state | zone)
  236|     p_state_given_zone: dict[str, dict[str, float]] = {}
  237|     for z in zones:
  238|         tot = zone_marg.get(z, 0)
  239|         p_state_given_zone[z] = {
  240|             s: (float(joint.get((s, z), 0)) / tot if tot > 0 else 0.0) for s in states
  241|         }
  242| 
  243|     # Lift: P(z|s) / P(z)  — concentration of state s in zone z
  244|     zone_prior = {z: (zone_marg.get(z, 0) / n if n > 0 else 0.0) for z in zones}
  245|     lift: dict[str, dict[str, float]] = {}
  246|     for s in states:
  247|         lift[s] = {}
  248|         for z in zones:
  249|             prior = zone_prior[z]
  250|             pz_s = p_zone_given_state[s][z]
  251|             lift[s][z] = (pz_s / prior) if prior > 0 else 0.0
  252| 
  253|     # Top concentration pairs (lift>=1.5 and count>=min_n)
  254|     concentrations = []
  255|     for s in states:
  256|         for z in zones:
  257|             c = int(joint.get((s, z), 0))
  258|             if c < 30:
  259|                 continue
  260|             L = lift[s][z]
  261|             if L < 1.25:
  262|                 continue
  263|             concentrations.append(
  264|                 {
  265|                     "crt_state": s,
  266|                     "zone_id": z,
  267|                     "count": c,
  268|                     "p_zone_given_state": p_zone_given_state[s][z],
  269|                     "p_state_given_zone": p_state_given_zone[z][s],
  270|                     "lift": L,
  271|                     "zone_prior": zone_prior[z],
  272|                 }
  273|             )
  274|     concentrations.sort(key=lambda r: (-r["lift"], -r["count"]))
  275| 
  276|     # Zone-entry events: first bar of a new best_zone run
  277|     zone_entry_state = Counter()  # (state, zone_entered)
  278|     zone_entry_n = Counter()  # zone_entered
  279|     prev_z = None
  280|     for lab in labels:
  281|         if prev_z is None or lab.zone_id != prev_z:
  282|             zone_entry_state[(lab.crt_state, lab.zone_id)] += 1
  283|             zone_entry_n[lab.zone_id] += 1
  284|         prev_z = lab.zone_id
  285| 
  286|     zone_entry_p_state: dict[str, dict[str, float]] = {}
  287|     for z in zones:
  288|         tot = zone_entry_n.get(z, 0)
  289|         zone_entry_p_state[z] = {
  290|             s: (float(zone_entry_state.get((s, z), 0)) / tot if tot > 0 else 0.0)
  291|             for s in states
  292|         }
  293| 
  294|     # CRT state-entry events: first bar of a new CRT state run
  295|     state_entry_zone = Counter()  # (state_entered, zone)
  296|     state_entry_n = Counter()
  297|     prev_s = None
  298|     for lab in labels:
  299|         if prev_s is None or lab.crt_state != prev_s:
  300|             state_entry_zone[(lab.crt_state, lab.zone_id)] += 1
  301|             state_entry_n[lab.crt_state] += 1
  302|         prev_s = lab.crt_state
  303| 
  304|     state_entry_p_zone: dict[str, dict[str, float]] = {}
  305|     for s in states:
  306|         tot = state_entry_n.get(s, 0)
  307|         state_entry_p_zone[s] = {
  308|             z: (float(state_entry_zone.get((s, z), 0)) / tot if tot > 0 else 0.0)
  309|             for z in zones
  310|         }
  311| 
  312|     # TRADE_OPENED / EXECUTION focus slice
  313|     open_actions = [
  314|         lab for lab in labels if "TRADE_OPENED" in (lab.crt_action or "")
  315|     ]
  316|     exec_bars = [lab for lab in labels if lab.crt_state == "EXECUTION"]
  317|     open_zone = Counter(lab.zone_id for lab in open_actions)
  318|     exec_zone = Counter(lab.zone_id for lab in exec_bars)
  319| 
  320|     return {
  321|         "schema_version": "crt_zone_crosstab_v1",
  322|         "n_bars": n,
  323|         "states": states,
  324|         "zones": zones,
  325|         "state_marginal": {s: int(state_marg.get(s, 0)) for s in states},
  326|         "zone_marginal": {z: int(zone_marg.get(z, 0)) for z in zones},
  327|         "count_matrix": {
  328|             "rows": states,
  329|             "cols": zones,
  330|             "counts": count_matrix,
  331|         },
  332|         "p_zone_given_state": p_zone_given_state,
  333|         "p_state_given_zone": p_state_given_zone,
  334|         "lift_zone_given_state": lift,
  335|         "concentrations": concentrations,
  336|         "zone_entry": {
  337|             "n_by_zone": {z: int(zone_entry_n.get(z, 0)) for z in zones},
  338|             "p_crt_state_on_entry": zone_entry_p_state,
  339|         },
  340|         "crt_state_entry": {
  341|             "n_by_state": {s: int(state_entry_n.get(s, 0)) for s in states},
  342|             "p_zone_on_entry": state_entry_p_zone,
  343|         },
  344|         "trade_opened": {
  345|             "n": len(open_actions),
  346|             "zone_counts": dict(open_zone),
  347|             "p_zone": {
  348|                 z: (open_zone.get(z, 0) / len(open_actions) if open_actions else 0.0)
  349|                 for z in zones
  350|             },
  351|         },
  352|         "execution_state": {
  353|             "n": len(exec_bars),
  354|             "zone_counts": dict(exec_zone),
  355|             "p_zone": {
  356|                 z: (exec_zone.get(z, 0) / len(exec_bars) if exec_bars else 0.0)
  357|                 for z in zones
  358|             },
  359|         },
  360|     }

### research.zone_mapping.crt_zone_crosstab:_ordered_union  (src/research/zone_mapping/crt_zone_crosstab.py:194-199)
  194| def _ordered_union(preferred: list[str], seen: set[str]) -> list[str]:
  195|     out = [s for s in preferred if s in seen]
  196|     for s in sorted(seen):
  197|         if s not in out:
  198|             out.append(s)
  199|     return out

### research.zone_mapping.crt_zone_crosstab:crosstab_to_markdown  (src/research/zone_mapping/crt_zone_crosstab.py:363-467)
  363| def crosstab_to_markdown(xt: Mapping[str, Any], *, title: str = "CRT State × Zone Cross-Tab") -> str:
  364|     states = xt.get("states") or []
  365|     zones = xt.get("zones") or []
  366|     counts = (xt.get("count_matrix") or {}).get("counts") or []
  367|     lines = [
  368|         f"# {title}",
  369|         "",
  370|         f"**Bars (joint):** {xt.get('n_bars')}",
  371|         "",
  372|         "## Count matrix (rows = CRT state, cols = zone)",
  373|         "",
  374|     ]
  375|     header = "| CRT \\ Zone | " + " | ".join(zones) + " | total |"
  376|     sep = "|---|" + "|".join(["---:" for _ in zones]) + "|---:|"
  377|     lines.extend([header, sep])
  378|     sm = xt.get("state_marginal") or {}
  379|     for i, s in enumerate(states):
  380|         row = counts[i] if i < len(counts) else [0] * len(zones)
  381|         cells = " | ".join(str(int(c)) for c in row)
  382|         lines.append(f"| {s} | {cells} | {sm.get(s, 0)} |")
  383|     zm = xt.get("zone_marginal") or {}
  384|     tot_cells = " | ".join(str(int(zm.get(z, 0))) for z in zones)
  385|     lines.append(f"| **total** | {tot_cells} | {xt.get('n_bars')} |")
  386| 
  387|     lines.extend(["", "## P(zone | CRT state) — concentration of structure in geometry", ""])
  388|     pzs = xt.get("p_zone_given_state") or {}
  389|     lines.append("| CRT \\ Zone | " + " | ".join(zones) + " |")
  390|     lines.append("|---|" + "|".join(["---:" for _ in zones]) + "|")
  391|     for s in states:
  392|         row = pzs.get(s) or {}
  393|         cells = " | ".join(f"{float(row.get(z, 0)):.3f}" for z in zones)
  394|         lines.append(f"| {s} | {cells} |")
  395| 
  396|     lines.extend(["", "## Lift P(z|s)/P(z) — values ≫ 1 mean state is concentrated in zone", ""])
  397|     lift = xt.get("lift_zone_given_state") or {}
  398|     lines.append("| CRT \\ Zone | " + " | ".join(zones) + " |")
  399|     lines.append("|---|" + "|".join(["---:" for _ in zones]) + "|")
  400|     for s in states:
  401|         row = lift.get(s) or {}
  402|         cells = " | ".join(f"{float(row.get(z, 0)):.2f}" for z in zones)
  403|         lines.append(f"| {s} | {cells} |")
  404| 
  405|     lines.extend(["", "## Top concentrations (lift ≥ 1.25, n ≥ 30)", ""])
  406|     lines.append("| CRT state | Zone | n | P(z\\|s) | P(s\\|z) | lift |")
  407|     lines.append("|---|---|---:|---:|---:|---:|")
  408|     for r in (xt.get("concentrations") or [])[:25]:
  409|         lines.append(
  410|             f"| {r['crt_state']} | {r['zone_id']} | {r['count']} | "
  411|             f"{r['p_zone_given_state']:.3f} | {r['p_state_given_zone']:.3f} | {r['lift']:.2f} |"
  412|         )
  413| 
  414|     lines.extend(["", "## Zone entry — P(CRT state | first bar of zone run)", ""])
  415|     ze = (xt.get("zone_entry") or {}).get("p_crt_state_on_entry") or {}
  416|     lines.append("| Zone entered \\ CRT | " + " | ".join(states) + " | n_entries |")
  417|     lines.append("|---|" + "|".join(["---:" for _ in states]) + "|---:|")
  418|     n_ze = (xt.get("zone_entry") or {}).get("n_by_zone") or {}
  419|     for z in zones:
  420|         row = ze.get(z) or {}
  421|         cells = " | ".join(f"{float(row.get(s, 0)):.3f}" for s in states)
  422|         lines.append(f"| {z} | {cells} | {n_ze.get(z, 0)} |")
  423| 
  424|     lines.extend(["", "## CRT state entry — P(zone | first bar of CRT state run)", ""])
  425|     se = (xt.get("crt_state_entry") or {}).get("p_zone_on_entry") or {}
  426|     lines.append("| CRT entered \\ Zone | " + " | ".join(zones) + " | n_entries |")
  427|     lines.append("|---|" + "|".join(["---:" for _ in zones]) + "|---:|")
  428|     n_se = (xt.get("crt_state_entry") or {}).get("n_by_state") or {}
  429|     for s in states:
  430|         row = se.get(s) or {}
  431|         cells = " | ".join(f"{float(row.get(z, 0)):.3f}" for z in zones)
  432|         lines.append(f"| {s} | {cells} | {n_se.get(s, 0)} |")
  433| 
  434|     to = xt.get("trade_opened") or {}
  435|     lines.extend(
  436|         [
  437|             "",
  438|             f"## TRADE_OPENED zone distribution (n={to.get('n', 0)})",
  439|             "",
  440|             "| Zone | count | P |",
  441|             "|---|---:|---:|",
  442|         ]
  443|     )
  444|     for z in zones:
  445|         c = (to.get("zone_counts") or {}).get(z, 0)
  446|         p = (to.get("p_zone") or {}).get(z, 0.0)
  447|         if c or p:
  448|             lines.append(f"| {z} | {c} | {float(p):.3f} |")
  449| 
  450|     ex = xt.get("execution_state") or {}
  451|     lines.extend(
  452|         [
  453|             "",
  454|             f"## EXECUTION-state bars zone distribution (n={ex.get('n', 0)})",
  455|             "",
  456|             "| Zone | count | P |",
  457|             "|---|---:|---:|",
  458|         ]
  459|     )
  460|     for z in zones:
  461|         c = (ex.get("zone_counts") or {}).get(z, 0)
  462|         p = (ex.get("p_zone") or {}).get(z, 0.0)
  463|         if c or p:
  464|             lines.append(f"| {z} | {c} | {float(p):.3f} |")
  465| 
  466|     lines.append("")
  467|     return "\n".join(lines)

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


============================== PACKET B-0394 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0394 (tier B) - root research.zone_mapping.displacement_zone_event_study:event_study_to_markdown
- Intended behaviour (spec):
  [research.zone_mapping.displacement_zone_event_study] (authority: src/research/zone_mapping/displacement_zone_event_study.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Lead/lag event study: CRT DISPLACEMENT starts vs zone assignments.
  - For each bar where CRT state first enters DISPLACEMENT: - window [t-H, t+H] of best_zone_id (default H=10) - occupancy of rare geometry zones {zone_1, zone_4, zone_5, zone_6} - timing of transitions *into* those zones relative to t=0
  - Research-only. No admission authority.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): event_study_to_markdown -> run_study_from_csv [i] -> compute_displacement_zone_event_study -> _zone_at
- Called from: scripts.research.build_displacement_zone_event_study:main

CODE (only these functions are under review; STUBS are context only)
### research.zone_mapping.displacement_zone_event_study:event_study_to_markdown  (src/research/zone_mapping/displacement_zone_event_study.py:214-301)
  214| def event_study_to_markdown(es: Mapping[str, Any], *, title: str = "") -> str:
  215|     from config_layer.strict_config import require
  216| 
  217|     H = int(require(es, "half_window", section_name="event_study",
  218|                     consumer="event_study_to_markdown"))
  219|     rare = require(es, "rare_zones", section_name="event_study",
  220|                    consumer="event_study_to_markdown")
  221|     lags = require(es, "lags", section_name="event_study",
  222|                    consumer="event_study_to_markdown")
  223|     prof = require(es, "lag_profiles", section_name="event_study",
  224|                    consumer="event_study_to_markdown")
  225|     lines = [
  226|         title or "# DISPLACEMENT lead/lag × rare zones",
  227|         "",
  228|         f"**DISPLACEMENT starts:** {require(es, 'n_displacement_starts', section_name='event_study', consumer='event_study_to_markdown')}  ·  "
  229|         f"**Window:** [{ -H}, +{H}]  ·  "
  230|         f"**Rare zones:** {', '.join(rare)}",
  231|         "",
  232|         f"**Baseline rare-zone rate (all bars):** {100 * float(require(es, 'baseline_rare_zone_rate', section_name='event_study', consumer='event_study_to_markdown')):.2f}%",
  233|         "",
  234|         "## Rare-zone occupancy by lag (relative to DISPLACEMENT start t=0)",
  235|         "",
  236|         "| lag | n | P(rare) | P(z1) | P(z4) | P(z5) | P(z6) |",
  237|         "|---:|---:|---:|---:|---:|---:|---:|",
  238|     ]
  239|     for tau in lags:
  240|         r = prof[str(tau)]
  241|         lines.append(
  242|             "| {tau:+d} | {n} | {pr:.3f} | {p1:.3f} | {p4:.3f} | {p5:.3f} | {p6:.3f} |".format(
  243|                 tau=int(tau),
  244|                 n=r["n_events_defined"],
  245|                 pr=float(r["p_rare_union"]),
  246|                 p1=float(r["p_zone_1"]),
  247|                 p4=float(r["p_zone_4"]),
  248|                 p5=float(r["p_zone_5"]),
  249|                 p6=float(r["p_zone_6"]),
  250|             )
  251|         )
  252| 
  253|     lines.extend(
  254|         [
  255|             "",
  256|             "## Timing of first transition *into* rare zones (within window)",
  257|             "",
  258|             "Lag of first entry into each rare zone after aligning DISPLACEMENT starts "
  259|             "(negative = before CRT transition, 0 = same bar, positive = after).",
  260|             "",
  261|             "| Zone | n_events_with_entry | mean_lag | median_lag | P(before) | P(at 0) | P(after) |",
  262|             "|---|---:|---:|---:|---:|---:|---:|",
  263|         ]
  264|     )
  265|     timing = es.get("rare_entry_timing") or {}
  266|     for key in list(rare) + ["any_rare"]:
  267|         t = timing.get(key) or {}
  268|         if not t.get("n"):
  269|             lines.append(f"| {key} | 0 | — | — | — | — | — |")
  270|             continue
  271|         lines.append(
  272|             "| {k} | {n} | {mn:.2f} | {md:.1f} | {fb:.3f} | {f0:.3f} | {fa:.3f} |".format(
  273|                 k=key,
  274|                 n=t["n"],
  275|                 mn=float(t["mean_lag"]),
  276|                 md=float(t["median_lag"]),
  277|                 fb=float(t["frac_before"]),
  278|                 f0=float(t["frac_at_0"]),
  279|                 fa=float(t["frac_after"]),
  280|             )
  281|         )
  282| 
  283|     # Histograms for any_rare and each zone
  284|     lines.extend(["", "## Entry lag histograms (counts)", ""])
  285|     for key in list(rare) + ["any_rare"]:
  286|         t = timing.get(key) or {}
  287|         hist = t.get("histogram") or {}
  288|         if not t.get("n"):
  289|             continue
  290|         lines.append(f"### {key} (n={t['n']})")
  291|         lines.append("")
  292|         lines.append("| lag | count |")
  293|         lines.append("|---:|---:|")
  294|         for tau in lags:
  295|             c = int(hist.get(str(tau), 0))
  296|             if c:
  297|                 lines.append(f"| {int(tau):+d} | {c} |")
  298|         lines.append("")
  299| 
  300|     lines.append("")
  301|     return "\n".join(lines)

### research.zone_mapping.displacement_zone_event_study:run_study_from_csv  (src/research/zone_mapping/displacement_zone_event_study.py:304-318)
  304| def run_study_from_csv(
  305|     csv_path: str,
  306|     *,
  307|     instrument: str = "XAUUSD",
  308|     half_window: int = DEFAULT_HALF_WINDOW,
  309| ) -> tuple[dict[str, Any], list[BarJointLabel]]:
  310|     labels = collect_crt_zone_joint_labels(csv_path, instrument=instrument)
  311|     es = compute_displacement_zone_event_study(labels, half_window=half_window)
  312|     es["meta"] = {
  313|         "csv_path": csv_path,
  314|         "instrument": instrument,
  315|         "half_window": half_window,
  316|         "n_labels": len(labels),
  317|     }
  318|     return es, labels

### research.zone_mapping.displacement_zone_event_study:compute_displacement_zone_event_study  (src/research/zone_mapping/displacement_zone_event_study.py:58-211)
   58| def compute_displacement_zone_event_study(
   59|     labels: Sequence[BarJointLabel],
   60|     *,
   61|     half_window: int = DEFAULT_HALF_WINDOW,
   62|     rare_zones: Sequence[str] = RARE_ZONES,
   63| ) -> dict[str, Any]:
   64|     """
   65|     Align DISPLACEMENT starts; summarize zone path in [−H, +H].
   66| 
   67|     Returns occupancy by lag, rare-zone rates, and entry-timing of rare zones.
   68|     """
   69|     H = int(half_window)
   70|     rare = tuple(rare_zones)
   71|     events = find_displacement_starts(labels)
   72|     lags = list(range(-H, H + 1))
   73| 
   74|     # Per-lag zone counts (over events with defined bar at that lag)
   75|     zone_at_lag: dict[int, Counter] = {tau: Counter() for tau in lags}
   76|     n_defined_at_lag: Counter = Counter()
   77|     rare_hits_at_lag: Counter = Counter()  # events with zone in rare at lag
   78| 
   79|     # First transition into each rare zone within window, relative lag
   80|     # (only counting first entry into that zone in the window, if any)
   81|     first_entry_lag: dict[str, list[int]] = {z: [] for z in rare}
   82|     any_rare_entry_lags: list[int] = []  # first rare-zone entry among any of rare
   83| 
   84|     # Also: lag of zone transition INTO rare that is nearest to 0 (signed)
   85|     entry_events_all: list[dict[str, Any]] = []
   86| 
   87|     for ev in events:
   88|         t0 = ev.t0_index
   89|         # path for this event
   90|         path: dict[int, Optional[str]] = {}
   91|         for tau in lags:
   92|             z = _zone_at(labels, t0 + tau)
   93|             path[tau] = z
   94|             if z is not None:
   95|                 n_defined_at_lag[tau] += 1
   96|                 zone_at_lag[tau][z] += 1
   97|                 if z in rare:
   98|                     rare_hits_at_lag[tau] += 1
   99| 
  100|         # transitions into rare zones within window
  101|         first_rare_tau: Optional[int] = None
  102|         seen_entry: set[str] = set()
  103|         for tau in lags:
  104|             i = t0 + tau
  105|             if i <= 0 or i >= len(labels):
  106|                 continue
  107|             z_now = labels[i].zone_id
  108|             z_prev = labels[i - 1].zone_id
  109|             if z_now in rare and z_now != z_prev:
  110|                 entry_events_all.append(
  111|                     {
  112|                         "event_ts": ev.timestamp,
  113|                         "lag": tau,
  114|                         "zone_entered": z_now,
  115|                         "zone_from": z_prev,
  116|                         "crt_state_at_entry": labels[i].crt_state,
  117|                     }
  118|                 )
  119|                 if z_now not in seen_entry:
  120|                     first_entry_lag[z_now].append(tau)
  121|                     seen_entry.add(z_now)
  122|                 if first_rare_tau is None:
  123|                     first_rare_tau = tau
  124|         if first_rare_tau is not None:
  125|             any_rare_entry_lags.append(first_rare_tau)
  126| 
  127|     n_ev = len(events)
  128|     # P(zone | lag) and rare rate
  129|     lag_profiles: dict[str, Any] = {}
  130|     for tau in lags:
  131|         n_def = int(n_defined_at_lag[tau])
  132|         counts = zone_at_lag[tau]
  133|         lag_profiles[str(tau)] = {
  134|             "n_events_defined": n_def,
  135|             "zone_counts": dict(counts),
  136|             "p_zone": {
  137|                 z: (float(counts[z]) / n_def if n_def > 0 else 0.0) for z in counts
  138|             },
  139|             "rare_zone_rate": (
  140|                 float(rare_hits_at_lag[tau]) / n_def if n_def > 0 else 0.0
  141|             ),
  142|             "p_zone_1": float(counts.get("zone_1", 0)) / n_def if n_def else 0.0,
  143|             "p_zone_4": float(counts.get("zone_4", 0)) / n_def if n_def else 0.0,
  144|             "p_zone_5": float(counts.get("zone_5", 0)) / n_def if n_def else 0.0,
  145|             "p_zone_6": float(counts.get("zone_6", 0)) / n_def if n_def else 0.0,
  146|             "p_rare_union": (
  147|                 float(rare_hits_at_lag[tau]) / n_def if n_def > 0 else 0.0
  148|             ),
  149|         }
  150| 
  151|     def _hist(lags_list: list[int]) -> dict[str, int]:
  152|         c = Counter(lags_list)
  153|         return {str(tau): int(c.get(tau, 0)) for tau in lags}
  154| 
  155|     def _summary(lags_list: list[int]) -> dict[str, Any]:
  156|         if not lags_list:
  157|             return {
  158|                 "n": 0,
  159|                 "mean_lag": None,
  160|                 "median_lag": None,
  161|                 "frac_before": None,
  162|                 "frac_at_0": None,
  163|                 "frac_after": None,
  164|             }
  165|         srt = sorted(lags_list)
  166|         mid = srt[len(srt) // 2]
  167|         n = len(lags_list)
  168|         return {
  169|             "n": n,
  170|             "mean_lag": float(sum(lags_list) / n),
  171|             "median_lag": float(mid),
  172|             "frac_before": sum(1 for x in lags_list if x < 0) / n,
  173|             "frac_at_0": sum(1 for x in lags_list if x == 0) / n,
  174|             "frac_after": sum(1 for x in lags_list if x > 0) / n,
  175|             "histogram": _hist(lags_list),
  176|         }
  177| 
  178|     entry_timing = {
  179|         z: {
  180|             "first_entry_lags": first_entry_lag[z],
  181|             **_summary(first_entry_lag[z]),
  182|         }
  183|         for z in rare
  184|     }
  185|     entry_timing["any_rare"] = {
  186|         "first_entry_lags": any_rare_entry_lags,
  187|         **_summary(any_rare_entry_lags),
  188|     }
  189| 
  190|     # Baseline rare rate on full label stream (for comparison)
  191|     n_all = len(labels)
  192|     baseline_rare = (
  193|         sum(1 for lab in labels if lab.zone_id in rare) / n_all if n_all else 0.0
  194|     )
  195| 
  196|     return {
  197|         "schema_version": "displacement_zone_event_study_v1",
  198|         "half_window": H,
  199|         "rare_zones": list(rare),
  200|         "n_displacement_starts": n_ev,
  201|         "n_joint_bars": n_all,
  202|         "baseline_rare_zone_rate": baseline_rare,
  203|         "lags": lags,
  204|         "lag_profiles": lag_profiles,
  205|         "rare_entry_timing": entry_timing,
  206|         "n_rare_zone_entry_events_in_windows": len(entry_events_all),
  207|         "events_sample": [
  208|             {"timestamp": e.timestamp, "candle_index": e.candle_index}
  209|             for e in events[:20]
  210|         ],
  211|     }
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.strict_config:require  src/config_layer/strict_config.py:90  `def require(`  - Return ``section[key]``; raise ``ConfigKeyMissingError`` if the key is absent.
- research.zone_mapping.crt_zone_crosstab:collect_crt_zone_joint_labels  src/research/zone_mapping/crt_zone_crosstab.py:68  `def collect_crt_zone_joint_labels(`  - Align CRT post-candle state with mapper best_zone_id on every post-init bar.
- research.zone_mapping.displacement_zone_event_study:find_displacement_starts  src/research/zone_mapping/displacement_zone_event_study.py:35  `def find_displacement_starts(labels: Sequence[BarJointLabel]) -> list[DisplacementEvent]:`  - Indices of first bar of each DISPLACEMENT run.
TRIVIAL (omitted, <= 4 lines): _zone_at

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
_hist, _summary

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


============================== PACKET B-0395 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0395 (tier B) - root research.zone_mapping.gaussian_delta_gap_eval:run_from_csv
- Intended behaviour (spec):
  [research.zone_mapping.gaussian_delta_gap_eval] (authority: src/research/zone_mapping/gaussian_delta_gap_eval.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - H-GAUSS-DELTA-001 — calibration gap Δ = ML − H evaluation (measure-only).
  - Implements the frozen protocol in: docs/research-readiness/h-gauss-delta-001-preregistration.md
  - Primary signal: signed delta = score_ml - score_h NOT consensus / coordinator. No fusion authority.
  - Reuses dual-score bar collection from gaussian_family_shadow_eval.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _apply_residual -> _tercile_edges [i] -> _perm_spearman_p [i] -> _spearman -> _ranks -> _pearson -> _tercile_econ [i] -> _mean
- Called from: research.zone_mapping.gaussian_delta_gap_eval:_score_tercile_econ, research.zone_mapping.gaussian_delta_gap_eval:evaluate_stratum

CODE (only these functions are under review; STUBS are context only)
### research.zone_mapping.gaussian_delta_gap_eval:_perm_spearman_p  (src/research/zone_mapping/gaussian_delta_gap_eval.py:163-184)
  163| def _perm_spearman_p(
  164|     x: Sequence[float],
  165|     y: Sequence[float],
  166|     *,
  167|     n_perm: int = N_PERM,
  168|     seed: int = PERM_SEED,
  169| ) -> tuple[Optional[float], Optional[float]]:
  170|     """Two-sided perm p for Spearman(x,y); returns (rho, p)."""
  171|     rho = _spearman(x, y)
  172|     if rho is None:
  173|         return (None, None)
  174|     rng = random.Random(seed)
  175|     y_list = list(y)
  176|     abs_rho = abs(rho)
  177|     ge = 0
  178|     for _ in range(n_perm):
  179|         rng.shuffle(y_list)
  180|         r = _spearman(x, y_list)
  181|         if r is not None and abs(r) >= abs_rho:
  182|             ge += 1
  183|     p = (ge + 1) / (n_perm + 1)
  184|     return (rho, p)

### research.zone_mapping.gaussian_delta_gap_eval:_spearman  (src/research/zone_mapping/gaussian_delta_gap_eval.py:63-70)
   63| def _spearman(xs: Sequence[float], ys: Sequence[float]) -> Optional[float]:
   64|     """Spearman rank correlation (average ranks for ties)."""
   65|     n = len(xs)
   66|     if n < 3 or n != len(ys):
   67|         return None
   68|     rx = _ranks(xs)
   69|     ry = _ranks(ys)
   70|     return _pearson(rx, ry)

### research.zone_mapping.gaussian_delta_gap_eval:_ranks  (src/research/zone_mapping/gaussian_delta_gap_eval.py:73-86)
   73| def _ranks(vals: Sequence[float]) -> list[float]:
   74|     n = len(vals)
   75|     order = sorted(range(n), key=lambda i: vals[i])
   76|     ranks = [0.0] * n
   77|     i = 0
   78|     while i < n:
   79|         j = i
   80|         while j + 1 < n and vals[order[j + 1]] == vals[order[i]]:
   81|             j += 1
   82|         avg = (i + j) / 2.0 + 1.0  # 1-based average rank
   83|         for k in range(i, j + 1):
   84|             ranks[order[k]] = avg
   85|         i = j + 1
   86|     return ranks

### research.zone_mapping.gaussian_delta_gap_eval:_pearson  (src/research/zone_mapping/gaussian_delta_gap_eval.py:89-100)
   89| def _pearson(xs: Sequence[float], ys: Sequence[float]) -> Optional[float]:
   90|     n = len(xs)
   91|     if n < 3:
   92|         return None
   93|     mx = sum(xs) / n
   94|     my = sum(ys) / n
   95|     num = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
   96|     dx = math.sqrt(sum((x - mx) ** 2 for x in xs))
   97|     dy = math.sqrt(sum((y - my) ** 2 for y in ys))
   98|     if dx <= 0 or dy <= 0:
   99|         return None
  100|     return float(num / (dx * dy))

### research.zone_mapping.gaussian_delta_gap_eval:_tercile_econ  (src/research/zone_mapping/gaussian_delta_gap_eval.py:318-339)
  318| def _tercile_econ(
  319|     deltas: Sequence[float],
  320|     net_rs: Sequence[float],
  321|     edges: tuple[float, float],
  322| ) -> dict[str, Any]:
  323|     lo, hi = edges
  324|     top = [r for d, r in zip(deltas, net_rs) if d >= hi]
  325|     bot = [r for d, r in zip(deltas, net_rs) if d <= lo]
  326|     e_top = _mean(top)
  327|     e_bot = _mean(bot)
  328|     return {
  329|         "n_top": len(top),
  330|         "n_bot": len(bot),
  331|         "e_top": (round(e_top, 4) if e_top is not None else None),
  332|         "e_bot": (round(e_bot, 4) if e_bot is not None else None),
  333|         "delta_e_top_minus_bot": (
  334|             round(e_top - e_bot, 4)
  335|             if e_top is not None and e_bot is not None
  336|             else None
  337|         ),
  338|         "edges": {"p33": lo, "p66": hi},
  339|     }
STUBS (callees outside this flow - signature + first docstring line only)
- research.zone_mapping.gaussian_delta_gap_eval:_percentile  src/research/zone_mapping/gaussian_delta_gap_eval.py:103  `def _percentile(sorted_vals: Sequence[float], p: float) -> float:`
TRIVIAL (omitted, <= 4 lines): _apply_residual, _tercile_edges, _mean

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


============================== PACKET B-0396 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0396 (tier B) - root research.zone_mapping.gaussian_delta_gap_eval:run_from_csv
- Intended behaviour (spec):
  [research.zone_mapping.gaussian_delta_gap_eval] (authority: src/research/zone_mapping/gaussian_delta_gap_eval.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - H-GAUSS-DELTA-001 — calibration gap Δ = ML − H evaluation (measure-only).
  - Implements the frozen protocol in: docs/research-readiness/h-gauss-delta-001-preregistration.md
  - Primary signal: signed delta = score_ml - score_h NOT consensus / coordinator. No fusion authority.
  - Reuses dual-score bar collection from gaussian_family_shadow_eval.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _score_tercile_econ -> _apply_bh_and_claims [i] -> _bh_significant -> report_to_markdown [i]
- Called from: research.zone_mapping.gaussian_delta_gap_eval:evaluate_instrument, research.zone_mapping.gaussian_delta_gap_eval:evaluate_stratum, scripts.research.build_gaussian_delta_gap_eval:_run_one

CODE (only these functions are under review; STUBS are context only)
### research.zone_mapping.gaussian_delta_gap_eval:_score_tercile_econ  (src/research/zone_mapping/gaussian_delta_gap_eval.py:342-347)
  342| def _score_tercile_econ(
  343|     scores: Sequence[float],
  344|     net_rs: Sequence[float],
  345| ) -> dict[str, Any]:
  346|     edges = _tercile_edges(scores)
  347|     return _tercile_econ(scores, net_rs, edges)

### research.zone_mapping.gaussian_delta_gap_eval:_apply_bh_and_claims  (src/research/zone_mapping/gaussian_delta_gap_eval.py:462-539)
  462| def _apply_bh_and_claims(stratum_results: list[dict[str, Any]]) -> dict[str, Any]:
  463|     """BH over primary cells' residual p-values; attach claim labels."""
  464|     primary = [s for s in stratum_results if s.get("primary") and not s.get("insufficient")]
  465|     # Family: each primary stratum contributes T-SP-RES-H and T-SP-RES-ML p-values
  466|     family: list[tuple[str, str, Optional[float]]] = []
  467|     for s in primary:
  468|         tests = s.get("tests") or {}
  469|         family.append(
  470|             (s["stratum"], "T-SP-RES-H", (tests.get("T-SP-RES-H") or {}).get("p_perm"))
  471|         )
  472|         family.append(
  473|             (s["stratum"], "T-SP-RES-ML", (tests.get("T-SP-RES-ML") or {}).get("p_perm"))
  474|         )
  475|     ps = [p for _, _, p in family]
  476|     sig = _bh_significant(ps, BH_Q)
  477|     sig_map: dict[tuple[str, str], bool] = {}
  478|     for (stratum, test_id, _), ok in zip(family, sig):
  479|         sig_map[(stratum, test_id)] = ok
  480| 
  481|     claims: dict[str, Any] = {}
  482|     any_informative = False
  483|     any_consumable = False
  484|     for s in stratum_results:
  485|         sid = s["stratum"]
  486|         if s.get("insufficient"):
  487|             claims[sid] = "INSUFFICIENT"
  488|             s["claim"] = "INSUFFICIENT"
  489|             continue
  490|         if not s.get("primary"):
  491|             claims[sid] = "DIAGNOSTIC_ONLY"
  492|             s["claim"] = "DIAGNOSTIC_ONLY"
  493|             continue
  494|         res_h_sig = sig_map.get((sid, "T-SP-RES-H"), False)
  495|         res_ml_sig = sig_map.get((sid, "T-SP-RES-ML"), False)
  496|         prov = s.get("provisional") or {}
  497|         residual_ok = res_h_sig or res_ml_sig
  498|         terc_ok = bool(prov.get("terc_d_positive"))
  499|         if residual_ok and terc_ok:
  500|             if (
  501|                 prov.get("top_delta_e_positive")
  502|                 and prov.get("beats_h_top")
  503|                 and prov.get("beats_ml_top")
  504|             ):
  505|                 claim = "CONSUMABLE_RESEARCH_ONLY"
  506|                 any_consumable = True
  507|             else:
  508|                 claim = "INFORMATIVE_NOT_CONSUMABLE"
  509|             any_informative = True
  510|         else:
  511|             claim = "NULL_CELL"
  512|         claims[sid] = claim
  513|         s["claim"] = claim
  514|         s["bh"] = {
  515|             "T-SP-RES-H_sig": res_h_sig,
  516|             "T-SP-RES-ML_sig": res_ml_sig,
  517|             "q": BH_Q,
  518|         }
  519| 
  520|     if any_consumable:
  521|         program_verdict = "CONSUMABLE_CANDIDATE_RESEARCH_ONLY"
  522|     elif any_informative:
  523|         program_verdict = "INFORMATIVE_NOT_CONSUMABLE"
  524|     elif all(
  525|         s.get("insufficient") for s in stratum_results if s.get("primary")
  526|     ):
  527|         program_verdict = "ALL_INSUFFICIENT"
  528|     else:
  529|         program_verdict = "H0_UPHELD_NULL"
  530| 
  531|     return {
  532|         "cell_claims": claims,
  533|         "program_verdict": program_verdict,
  534|         "bh_family_size": len(family),
  535|         "bh_q": BH_Q,
  536|         "coordinator_authorized": False,
  537|         "fusion_wire_authorized": False,
  538|         "removed_selector_flip_authorized": False,
  539|     }

### research.zone_mapping.gaussian_delta_gap_eval:_bh_significant  (src/research/zone_mapping/gaussian_delta_gap_eval.py:143-160)
  143| def _bh_significant(p_values: Sequence[Optional[float]], q: float = BH_Q) -> list[bool]:
  144|     """Benjamini–Hochberg; None p → not significant."""
  145|     indexed = [(i, p) for i, p in enumerate(p_values) if p is not None]
  146|     out = [False] * len(p_values)
  147|     m = len(indexed)
  148|     if m == 0:
  149|         return out
  150|     indexed.sort(key=lambda t: t[1])
  151|     thresh_rank = -1
  152|     for rank, (i, p) in enumerate(indexed, start=1):
  153|         if p <= (rank / m) * q:
  154|             thresh_rank = rank
  155|     if thresh_rank < 0:
  156|         return out
  157|     for rank, (i, p) in enumerate(indexed, start=1):
  158|         if rank <= thresh_rank:
  159|             out[i] = True
  160|     return out

### research.zone_mapping.gaussian_delta_gap_eval:report_to_markdown  (src/research/zone_mapping/gaussian_delta_gap_eval.py:648-733)
  648| def report_to_markdown(rep: Mapping[str, Any], *, title: str = "") -> str:
  649|     inst = rep.get("instrument", "?")
  650|     title = title or f"{PROGRAM} — {inst}"
  651|     lines = [
  652|         f"# {title}",
  653|         "",
  654|         f"**Program:** `{rep.get('program')}`  ·  **Schema:** `{rep.get('schema_version')}`",
  655|         f"**Authority:** research only  ·  **PRODUCTION_BEHAVIOR_CHANGED:** "
  656|         f"{rep.get('production_behavior_changed')}",
  657|         "",
  658|     ]
  659|     if rep.get("skipped"):
  660|         lines.append(f"**SKIPPED:** {rep.get('skip_reason')}")
  661|         lines.append("")
  662|         return "\n".join(lines)
  663| 
  664|     gate = rep.get("gate") or {}
  665|     lines.extend(
  666|         [
  667|             f"**Program verdict:** `{gate.get('program_verdict')}`",
  668|             f"**Coordinator authorized:** `{gate.get('coordinator_authorized')}` "
  669|             f"· **Fusion wire:** `{gate.get('fusion_wire_authorized')}` "
  670|             f"· **ML flip:** `{gate.get('removed_selector_flip_authorized')}`",
  671|             "",
  672|             f"Bars scored: {rep.get('n_bars_scored')}  ·  ML fallback: {rep.get('ml_fallback_rate')}",
  673|             f"CSV: `{rep.get('csv_path', '')}`",
  674|             "",
  675|             "## Cell claims",
  676|             "",
  677|             "| stratum | claim | n_oos | T-SP-RES-H p | T-SP-RES-ML p | Δ tercile lift |",
  678|             "|---|---|---:|---:|---:|---:|",
  679|         ]
  680|     )
  681|     for s in rep.get("strata") or []:
  682|         tests = s.get("tests") or {}
  683|         rh = (tests.get("T-SP-RES-H") or {}).get("p_perm")
  684|         rm = (tests.get("T-SP-RES-ML") or {}).get("p_perm")
  685|         lift = (tests.get("T-TERC-D") or {}).get("delta_e_top_minus_bot")
  686|         lines.append(
  687|             f"| {s.get('stratum')} | {s.get('claim')} | {s.get('n_oos')} | "
  688|             f"{rh} | {rm} | {lift} |"
  689|         )
  690| 
  691|     lines.extend(["", "## Primary strata detail (OOS)", ""])
  692|     for s in rep.get("strata") or []:
  693|         if not s.get("primary"):
  694|             continue
  695|         lines.append(f"### {s.get('stratum')} — `{s.get('claim')}`")
  696|         if s.get("insufficient"):
  697|             lines.append("")
  698|             lines.append(f"INSUFFICIENT (n_oos={s.get('n_oos')})")
  699|             lines.append("")
  700|             continue
  701|         tests = s.get("tests") or {}
  702|         lines.append("")
  703|         lines.append(
  704|             f"- mean Δ OOS: {s.get('mean_delta_oos')}  ·  H: {s.get('mean_h_oos')}  ·  "
  705|             f"ML: {s.get('mean_ml_oos')}"
  706|         )
  707|         for tid in ("T-SP-D", "T-SP-RES-H", "T-SP-RES-ML"):
  708|             t = tests.get(tid) or {}
  709|             lines.append(f"- {tid}: rho={t.get('rho')} p_perm={t.get('p_perm')}")
  710|         td = tests.get("T-TERC-D") or {}
  711|         lines.append(
  712|             f"- T-TERC-D: e_top={td.get('e_top')} e_bot={td.get('e_bot')} "
  713|             f"lift={td.get('delta_e_top_minus_bot')} (n_top={td.get('n_top')}, "
  714|             f"n_bot={td.get('n_bot')})"
  715|         )
  716|         bh = s.get("bh") or {}
  717|         lines.append(
  718|             f"- BH: RES-H_sig={bh.get('T-SP-RES-H_sig')} "
  719|             f"RES-ML_sig={bh.get('T-SP-RES-ML_sig')}"
  720|         )
  721|         lines.append("")
  722| 
  723|     lines.extend(
  724|         [
  725|             "## Notes",
  726|             "",
  727|             "- Primary signal is **signed Δ = ML − H**, not consensus.",
  728|             "- No GaussianCoordinator; no production wire.",
  729|             "- See prereg: `docs/research-readiness/h-gauss-delta-001-preregistration.md`.",
  730|             "",
  731|         ]
  732|     )
  733|     return "\n".join(lines)
STUBS (callees outside this flow - signature + first docstring line only)
- research.zone_mapping.gaussian_delta_gap_eval:_tercile_edges  src/research/zone_mapping/gaussian_delta_gap_eval.py:112  `def _tercile_edges(values: Sequence[float]) -> tuple[float, float]:`
- research.zone_mapping.gaussian_delta_gap_eval:_tercile_econ  src/research/zone_mapping/gaussian_delta_gap_eval.py:318  `def _tercile_econ(`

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

