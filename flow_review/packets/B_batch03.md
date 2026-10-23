
============================== PACKET B-0119#1/2 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0119#1/2 (tier B) - root identity.certify:main
- Intended behaviour (spec):
  [identity] (authority: src/identity/{check,store,hashes,query,certify}.py module docstrings; docs/governance/CANONICAL_LAYER_IDENTITY_CONTRACT.md, STORAGE_PRESERVATION_CONTRACT.md, PHYSICAL_STORAGE_ARCHITECTURE.md (all CLOSED/FROZEN v1.0.0); CLAUDE.md invariant RECOMPUTE != RECOVER)
  - Identity Check is the ONLY legal load path; hash comparison uses caller-supplied Class A snapshot bytes, never HEAD declarations.
  - A missing cost_model_id / fill_model_id / walk_kernel is UNIDENTIFIED, never a default.
  - Store is append-only; the writer will not emit a Class B record without the Class A snapshot the Identity Check requires; the reader returns PRESERVED records only.
  - Identity hash algorithms are frozen in the identity contract, not imported from HEAD schema.
  - Query joins are field equality of copied primary keys after Identity Check; no recompute of L1/L2 from L0, no folding occupancy from events, no import of feature_pipeline / encoder / crt_engine.
  - certify.py is SHADOW XAUUSD certification only: write-time producers may run there, query-time uses IdentityQuery only; not production, grants no G001.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> run_certification -> sha256_bytes -> _content_probe -> IdentityStore.__init__ -> IdentityStore._load_pk_index -> IdentityStore._layer_path -> _pk_tuple
- Called from: identity.check:_check_l0, identity.check:_check_l2, identity.check:_check_l3_event, identity.check:_check_l3_occupancy, identity.store:IdentityStore._binding_for

CODE (only these functions are under review; STUBS are context only)
### identity.certify:run_certification  (src/identity/certify.py:92-522)  [WINDOW 92-441 of a 431-line function: names defined above line 92 are out of view - list them under Need to see, do not guess]
   92| def run_certification(corpus_path: Path, store_root: Path) -> dict[str, Any]:
   93|     # CH-corpus-ssot (2026-10-08): bytes + identity from the corpus SSOT (corpus_store.load);
   94|     # the L0 snapshot stores exactly the bytes the SSOT admitted and hashed.
   95|     from data_ingestion.corpus_store import load as corpus_load
   96| 
   97|     corpus = corpus_load(corpus_path)
   98|     corpus_path = Path(corpus.path)
   99|     corpus_bytes = corpus.data
  100|     corpus_sha = corpus.sha256
  101|     assert sha256_bytes(corpus_bytes) == corpus_sha
  102|     rows = corpus.records()
  103|     store = IdentityStore(store_root)
  104|     snaps_l0 = {"corpus": corpus_bytes}
  105|     _progress(f"cert start rows={len(rows)} corpus_sha256={corpus_sha[:16]} store={store_root}")
  106| 
  107|     written = {k: 0 for k in (
  108|         "L0", "L1", "L2", "L3_OCCUPANCY", "L3_EVENT", "L4", "L5",
  109|     )}
  110|     write_fail = {STATUS_UNIDENTIFIED: 0, STATUS_IDENTITY_MISMATCH: 0, STATUS_IDENTITY_INCOMPLETE: 0}
  111|     errors: list[str] = []
  112|     crt_candle_errors = 0
  113|     crt_candle_error_sample: list[str] = []
  114|     engine_event_kinds: dict[str, int] = {}
  115|     occupancy_states: dict[str, int] = {}
  116|     skipped_events_missing_from_to = 0
  117|     crt_config_meta: dict[str, Any] = {}
  118| 
  119|     def _tally(result) -> None:
  120|         if result.status in write_fail:
  121|             write_fail[result.status] += 1
  122| 
  123|     def _count_layer(layer: str) -> int:
  124|         p = store._layer_path(layer)
  125|         if not p.is_file():
  126|             return 0
  127|         return sum(1 for line in p.open(encoding="utf-8") if line.strip())
  128| 
  129|     # ── L0 ────────────────────────────────────────────────────────────
  130|     l0_recs: list[dict[str, Any]] = []
  131|     if _count_layer("L0") >= len(rows):
  132|         for line in store._layer_path("L0").open(encoding="utf-8"):
  133|             if line.strip():
  134|                 l0_recs.append(json.loads(line))
  135|         written["L0"] = len(l0_recs)
  136|     else:
  137|         for row in rows:
  138|             rec = {
  139|                 "instrument": "XAUUSD",
  140|                 "timeframe": "M15",
  141|                 "bar_open_ts": _ts_iso(row["timestamp"]),
  142|                 "corpus_sha256": corpus_sha,
  143|                 "open": float(row["open"]),
  144|                 "high": float(row["high"]),
  145|                 "low": float(row["low"]),
  146|                 "close": float(row["close"]),
  147|                 "volume": float(row["volume"]),
  148|             }
  149|             r = store.write("L0", rec, snaps_l0)
  150|             _tally(r)
  151|             if r.preserved:
  152|                 written["L0"] += 1
  153|                 l0_recs.append(rec)
  154|             if written["L0"] % 5000 == 0:
  155|                 _progress(f"L0 written {written['L0']}/{len(rows)}")
  156| 
  157|     # ── L1 / L2 write-time producers ──────────────────────────────────
  158|     try:
  159|         if _count_layer("L1") >= max(written["L0"] - 300, 1) and _count_layer("L2") > 0:
  160|             written["L1"] = _count_layer("L1")
  161|             written["L2"] = _count_layer("L2")
  162|             raise _Skip("L1/L2 already present")
  163|         import pandas as pd
  164|         from features.feature_pipeline import FeaturePipeline
  165|         from features.feature_schema import CANONICAL_FEATURES, SCHEMA_VERSION
  166|         from features.feature_states import FeatureStateEncoder
  167| 
  168|         pdf = pd.DataFrame(rows)
  169|         for c in ("open", "high", "low", "close", "volume"):
  170|             pdf[c] = pd.to_numeric(pdf[c], errors="coerce")
  171|         pdf["timestamp"] = pdf["timestamp"]
  172|         _quiet_producers()
  173|         _progress(f"L1/L2 FeaturePipeline.run on {len(pdf)} rows")
  174|         enriched, _vectors = FeaturePipeline(pdf).run()
  175|         _progress(f"L1/L2 pipeline done rows={len(enriched)}")
  176|         names = list(CANONICAL_FEATURES)
  177|         order_bytes = json.dumps(names, sort_keys=False).encode()
  178|         order_hash = feature_order_hash(names)
  179|         encoder = FeatureStateEncoder()
  180|         states_snaps: dict[str, tuple[str, bytes]] = {}
  181|         for name in encoder.vector_bound_features:
  182|             spec = encoder.spec(name)
  183|             blob = json.dumps(spec.value_to_state, sort_keys=True, separators=(",", ":")).encode()
  184|             states_snaps[name] = (spec.fm_id, blob)
  185| 
  186|         ts_col = "timestamp" if "timestamp" in enriched.columns else None
  187|         for _, erow in enriched.iterrows():
  188|             raw_ts = str(erow[ts_col]) if ts_col else ""
  189|             bar_ts = _ts_iso(raw_ts)
  190|             l0_base = {
  191|                 "instrument": "XAUUSD",
  192|                 "timeframe": "M15",
  193|                 "bar_open_ts": bar_ts,
  194|                 "corpus_sha256": corpus_sha,
  195|             }
  196|             values = [float(erow[n]) for n in names]
  197|             l1 = {
  198|                 **l0_base,
  199|                 "schema_version": SCHEMA_VERSION,
  200|                 "FEATURE_ORDER_HASH": order_hash,
  201|                 "feature_dim": len(names),
  202|                 "values": values,
  203|             }
  204|             r = store.write("L1", l1, {"feature_order": order_bytes})
  205|             _tally(r)
  206|             if r.preserved:
  207|                 written["L1"] += 1
  208|             feats = {n: float(erow[n]) for n in encoder.vector_bound_features if n in erow.index}
  209|             classified = encoder.classify(feats)
  210|             for fname, token in classified.items():
  211|                 fm_id, blob = states_snaps[fname]
  212|                 l2 = {
  213|                     **l0_base,
  214|                     "fm_id": fm_id,
  215|                     "ontology_states_hash": sha256_bytes(blob),
  216|                     "state": token,
  217|                 }
  218|                 r2 = store.write("L2", l2, {"states": blob})
  219|                 _tally(r2)
  220|                 if r2.preserved:
  221|                     written["L2"] += 1
  222|             if written["L1"] % 5000 == 0:
  223|                 _progress(f"L1 written {written['L1']} L2 written {written['L2']}")
  224|     except _Skip:
  225|         pass
  226|     except Exception as exc:  # noqa: BLE001
  227|         errors.append(f"L1/L2 writer: {type(exc).__name__}: {exc}")
  228| 
  229|     # ── L3 / L4 write-time CRT engine ─────────────────────────────────
  230|     try:
  231|         from config_layer.crt_config_provenance import get_provenance
  232|         from config_layer.crt_engine_v2 import CRTEngine, Candle, EventLogger
  233|         from config_layer.production_config import PROD_VERSION, get_prod_config, get_prod_section
  234|         from config_layer.state_identity import VALID_TRANSITIONS
  235|         from runtime.backtest_v2 import HTFBuilder
  236|         from runtime.parent_crt_feed import ParentCRTFeed
  237| 
  238|         # Shadow cert must not append to the global crt_transitions.jsonl
  239|         # (multi-GB, fold-incomplete). Occupancy/events go to IdentityStore only.
  240|         EventLogger._emit_enveloped = lambda self, ev: None  # type: ignore[method-assign]
  241|         _quiet_producers()
  242| 
  243|         topo_obj = {k.name: [x.name for x in v] for k, v in VALID_TRANSITIONS.items()}
  244|         topo_bytes = json.dumps(topo_obj, sort_keys=True, separators=(",", ":")).encode()
  245|         topo_id = sha256_bytes(topo_bytes)
  246|         crt_cfg = get_prod_config("XAUUSD")
  247|         crt_prov = get_provenance(crt_cfg)
  248|         crt_config_meta = {
  249|             "version": PROD_VERSION,
  250|             "mode": crt_prov.mode.value,
  251|             "instrument": crt_prov.instrument,
  252|         }
  253|         _progress(
  254|             f"L3 CRTConfig version={PROD_VERSION} mode={crt_prov.mode.value} "
  255|             f"instrument={crt_prov.instrument}"
  256|         )
  257|         engine = CRTEngine.from_production(crt_cfg, PROD_VERSION)
  258|         # [EPIC-84 A3b] the engine's per-bar canonical features (same FeaturePipeline layer)
  259|         from features.bar_feature_frame import BarFeatureFrame
  260|         _bar_frame = BarFeatureFrame.from_csv(str(corpus_path))
  261|         bt_sec = get_prod_section("backtest")
  262|         htf_n = int(bt_sec["htf_candles_per_range"])
  263|         warmup_n = int(bt_sec["warmup_candles"])
  264|         htf = HTFBuilder(htf_n, "XAUUSD")
  265|         parent_feed = ParentCRTFeed.from_prod_config()
  266|         _progress(f"L3 HTF clock htf_candles_per_range={htf_n} warmup_candles={warmup_n}")
  267|         occ_already = _count_layer("L3_OCCUPANCY") >= len(l0_recs) and len(l0_recs) > 0
  268|         if occ_already:
  269|             written["L3_OCCUPANCY"] = _count_layer("L3_OCCUPANCY")
  270|             _progress(f"L3 occupancy already present ({written['L3_OCCUPANCY']}); still walk engine for events/L4")
  271|         seen_events = 0
  272|         initialised = False
  273|         prev_htf_id = ""
  274|         htf_remaining = htf_n
  275|         pending_l5: dict[str, Any] | None = None
  276|         l5_basis = engine_close_basis()
  277|         _progress(f"L3 engine walk {len(l0_recs)} candles")
  278|         for i, rec in enumerate(l0_recs, start=1):
  279|             candle = Candle(
  280|                 timestamp=datetime.fromisoformat(rec["bar_open_ts"]),
  281|                 open=rec["open"],
  282|                 high=rec["high"],
  283|                 low=rec["low"],
  284|                 close=rec["close"],
  285|                 volume=rec["volume"],
  286|             )
  287|             action: dict[str, Any] = {"action": "NONE"}
  288|             try:
  289|                 htf.push(candle)
  290|                 if parent_feed is not None:
  291|                     parent_feed.push(candle)
  292|                 if htf.current_htf_id != prev_htf_id:
  293|                     prev_htf_id = htf.current_htf_id
  294|                     htf_remaining = htf_n - 1
  295|                 else:
  296|                     htf_remaining = max(0, htf_remaining - 1)
  297|                 engine.state.htf_remaining_candles = htf_remaining
  298|                 engine.state.htf_window_candles = htf_n   # CH-timeframe-ssot-v2
  299|                 if i >= warmup_n:
  300|                     if not initialised:
  301|                         seed = htf.seed_candles()
  302|                         if seed:
  303|                             engine.initialise_range(seed, htf.current_htf_id, "OFF_SESSION")
  304|                             initialised = True
  305|                     elif initialised:
  306|                         parent_state = parent_feed.bias if parent_feed is not None else None
  307|                         parent_objective = (
  308|                             parent_feed.objective.status if parent_feed is not None else None
  309|                         )
  310|                         action = engine.process_candle(
  311|                             candle,
  312|                             htf.current_htf_id,
  313|                             parent_state=parent_state,
  314|                             parent_objective=parent_objective,
  315|                             bar_features=_bar_frame.for_candle(candle),
  316|                         )
  317|             except Exception as exc:
  318|                 action = {}
  319|                 crt_candle_errors += 1
  320|                 if len(crt_candle_error_sample) < 5:
  321|                     crt_candle_error_sample.append(f"{rec['bar_open_ts']}: {type(exc).__name__}: {exc}")
  322|             occ_state = engine.state.current_state.name
  323|             occupancy_states[occ_state] = occupancy_states.get(occ_state, 0) + 1
  324|             occ = {
  325|                 **{k: rec[k] for k in ("instrument", "timeframe", "bar_open_ts", "corpus_sha256")},
  326|                 "producer_id": "engine",
  327|                 "topology_id": topo_id,
  328|                 "track_id": "execution_tf",
  329|                 "state": occ_state,
  330|             }
  331|             if not occ_already:
  332|                 r = store.write("L3_OCCUPANCY", occ, {"topology": topo_bytes})
  333|                 _tally(r)
  334|                 if r.preserved:
  335|                     written["L3_OCCUPANCY"] += 1
  336|             log = engine.state.event_log
  337|             new = log[seen_events:]
  338|             seen_events = len(log)
  339|             close_kind = None
  340|             close_pnl = None
  341|             for ev in new:
  342|                 kind_raw = _state_name(getattr(ev, "event", None))
  343|                 engine_event_kinds[kind_raw] = engine_event_kinds.get(kind_raw, 0) + 1
  344|                 if kind_raw in L5_CLOSE_EVENTS:
  345|                     close_kind = kind_raw
  346|                     md = getattr(ev, "metadata", None) or {}
  347|                     if "pnl" in md:
  348|                         close_pnl = md.get("pnl")
  349|                 kind = kind_raw if kind_raw in ("STATE_TRANSITION", "RESET") else None
  350|                 if kind is None:
  351|                     continue
  352|                 state_from = _state_name(ev.state_from)
  353|                 state_to = _state_name(ev.state_to)
  354|                 if not state_from or not state_to:
  355|                     skipped_events_missing_from_to += 1
  356|                     write_fail[STATUS_IDENTITY_INCOMPLETE] += 1
  357|                     continue
  358|                 evt = {
  359|                     **{k: rec[k] for k in ("instrument", "timeframe", "bar_open_ts", "corpus_sha256")},
  360|                     "producer_id": "engine",
  361|                     "topology_id": topo_id,
  362|                     "track_id": "execution_tf",
  363|                     "state_from": state_from,
  364|                     "state_to": state_to,
  365|                     "event_kind": kind,
  366|                 }
  367|                 r = store.write("L3_EVENT", evt, {"topology": topo_bytes})
  368|                 _tally(r)
  369|                 if r.preserved:
  370|                     written["L3_EVENT"] += 1
  371|             if pending_l5 is not None:
  372|                 _update_path(pending_l5, rec)
  373|             if close_kind and pending_l5 is not None:
  374|                 trade = engine.state.active_trade
  375|                 pnl = close_pnl
  376|                 if pnl is None and trade is not None:
  377|                     pnl = getattr(trade, "pnl", None)
  378|                 risk = float(pending_l5["risk"])
  379|                 if pnl is None or risk <= 0:
  380|                     write_fail[STATUS_IDENTITY_INCOMPLETE] += 1
  381|                 else:
  382|                     try:
  383|                         l5 = build_l5_record(
  384|                             pending_l5["l4"],
  385|                             walk_kernel=l5_basis["walk_kernel"],
  386|                             cost_model_id=l5_basis["cost_model_id"],
  387|                             fill_model_id=l5_basis["fill_model_id"],
  388|                             y_R_gross=float(pnl) / risk,
  389|                             mfe=float(pending_l5["mfe"]),
  390|                             mae=float(pending_l5["mae"]),
  391|                             duration_bars=max(0, i - int(pending_l5["open_i"]) + 1),
  392|                             exit_reason=close_kind,
  393|                         )
  394|                     except L5WriteError as exc:
  395|                         errors.append(f"L5 writer: {exc}")
  396|                         write_fail[STATUS_UNIDENTIFIED] += 1
  397|                     else:
  398|                         r = store.write_l5_outcome(l5, {})
  399|                         _tally(r)
  400|                         if r.preserved:
  401|                             written["L5"] += 1
  402|                 pending_l5 = None
  403|             if isinstance(action, dict) and action.get("action") == "TRADE_OPENED":
  404|                 trade = engine.state.active_trade
  405|                 if trade is not None:
  406|                     d = str(trade.direction.value).lower()
  407|                     l4 = {
  408|                         **{k: rec[k] for k in ("instrument", "timeframe", "bar_open_ts", "corpus_sha256")},
  409|                         "direction": d if d in ("long", "short") else "long",
  410|                         "entry_px": float(trade.entry_price),
  411|                         "sl_px": float(trade.sl_price),
  412|                         "geometry_kind": "engine_trade",
  413|                         "geometry_schema": "dual_tp_partial",
  414|                         "tp1_px": float(trade.tp1_price),
  415|                         "tp2_px": float(trade.tp2_price),
  416|                     }
  417|                     r = store.write("L4", l4, {})
  418|                     _tally(r)
  419|                     if r.preserved:
  420|                         written["L4"] += 1
  421|                     risk = abs(float(l4["entry_px"]) - float(l4["sl_px"]))
  422|                     pending_l5 = {
  423|                         "l4": l4,
  424|                         "open_i": i,
  425|                         "entry_px": l4["entry_px"],
  426|                         "risk": risk,
  427|                         "direction": l4["direction"],
  428|                         "mfe": 0.0,
  429|                         "mae": 0.0,
  430|                     }
  431|                     _update_path(pending_l5, rec)
  432|             if i % 5000 == 0:
  433|                 _progress(
  434|                     f"L3 {i}/{len(l0_recs)} occ={written['L3_OCCUPANCY']} "
  435|                     f"events={written['L3_EVENT']} L4={written['L4']} "
  436|                     f"L5={written['L5']} crt_err={crt_candle_errors}"
  437|                 )
  438|     except Exception as exc:  # noqa: BLE001
  439|         errors.append(f"L3/L4/L5 writer: {type(exc).__name__}: {exc}")
  440| 
  441|     # ── QUERY (Identity Check only) ───────────────────────────────────
STUBS (callees outside this flow - signature + first docstring line only)
- identity.certify:render_report  src/identity/certify.py:525  `def render_report(report: dict[str, Any]) -> str:`
- data_ingestion.corpus_store:load  src/data_ingestion/corpus_store.py:707  `def load(`  - Return THE authoritative corpus for `path` (see the block comment above).
- identity.certify:_progress  src/identity/certify.py:40  `def _progress(msg: str) -> None:`
- identity.certify:_ts_iso  src/identity/certify.py:33  `def _ts_iso(raw: str) -> str:`
- identity.certify:_quiet_producers  src/identity/certify.py:71  `def _quiet_producers() -> None:`
- features.feature_pipeline:FeaturePipeline.__init__  src/features/feature_pipeline.py:443  `def __init__(`
- identity.hashes:feature_order_hash  src/identity/hashes.py:35  `def feature_order_hash(names: Sequence[str]) -> str:`  - SHA-256[:16] of ordered names. Matches identity contract / feature_schema algorithm
- features.feature_states:FeatureStateEncoder.__init__  src/features/feature_states.py:68  `def __init__(self, ontology: dict | None = None):`
- config_layer.production_config:get_prod_config  src/config_layer/production_config.py:272  `def get_prod_config(instrument: str) -> CRTConfig:`  - Build the production CRTConfig for the given instrument.
- config_layer.crt_config_provenance:get_provenance  src/config_layer/crt_config_provenance.py:129  `def get_provenance(cfg: CRTConfig) -> CRTConfigProvenance:`  - Return provenance or UNKNOWN if never stamped (this process).
- config_layer.production_config:get_prod_section  src/config_layer/production_config.py:490  `def get_prod_section(section: str, version: Optional[str] = None) -> dict:`  - Return a raw dict section from the production config JSON.
- runtime.crt_bar_driver:HTFBuilder.__init__  src/runtime/crt_bar_driver.py:42  `def __init__(self, candles_per_htf: int, instrument: str = "UNKNOWN", *,`
TRIVIAL (omitted, <= 4 lines): IdentityStore._layer_path

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.classify[4], ?.from_prod_config[33], ?.from_production[2], ?.push[6], ?.records[7], ?.sha256[2], ?.spec[3], config_layer.crt_engine_v2.Candle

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


============================== PACKET B-0119#2/2 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0119#2/2 (tier B) - root identity.certify:main
- Intended behaviour (spec):
  [identity] (authority: src/identity/{check,store,hashes,query,certify}.py module docstrings; docs/governance/CANONICAL_LAYER_IDENTITY_CONTRACT.md, STORAGE_PRESERVATION_CONTRACT.md, PHYSICAL_STORAGE_ARCHITECTURE.md (all CLOSED/FROZEN v1.0.0); CLAUDE.md invariant RECOMPUTE != RECOVER)
  - Identity Check is the ONLY legal load path; hash comparison uses caller-supplied Class A snapshot bytes, never HEAD declarations.
  - A missing cost_model_id / fill_model_id / walk_kernel is UNIDENTIFIED, never a default.
  - Store is append-only; the writer will not emit a Class B record without the Class A snapshot the Identity Check requires; the reader returns PRESERVED records only.
  - Identity hash algorithms are frozen in the identity contract, not imported from HEAD schema.
  - Query joins are field equality of copied primary keys after Identity Check; no recompute of L1/L2 from L0, no folding occupancy from events, no import of feature_pipeline / encoder / crt_engine.
  - certify.py is SHADOW XAUUSD certification only: write-time producers may run there, query-time uses IdentityQuery only; not production, grants no G001.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> run_certification -> sha256_bytes -> _content_probe -> IdentityStore.__init__ -> IdentityStore._load_pk_index -> IdentityStore._layer_path -> _pk_tuple
- Called from: identity.check:_check_l0, identity.check:_check_l2, identity.check:_check_l3_event, identity.check:_check_l3_occupancy, identity.store:IdentityStore._binding_for

CODE (only these functions are under review; STUBS are context only)
### identity.certify:run_certification  (src/identity/certify.py:92-522)  [WINDOW 412-522 of a 431-line function: names defined above line 412 are out of view - list them under Need to see, do not guess]
   92| def run_certification(corpus_path: Path, store_root: Path) -> dict[str, Any]:
   93|     # CH-corpus-ssot (2026-10-08): bytes + identity from the corpus SSOT (corpus_store.load);
   94|     # the L0 snapshot stores exactly the bytes the SSOT admitted and hashed.
   95|     from data_ingestion.corpus_store import load as corpus_load
   96| 
   97|     corpus = corpus_load(corpus_path)
   98|     corpus_path = Path(corpus.path)
  ...
  412|                         "geometry_kind": "engine_trade",
  413|                         "geometry_schema": "dual_tp_partial",
  414|                         "tp1_px": float(trade.tp1_price),
  415|                         "tp2_px": float(trade.tp2_price),
  416|                     }
  417|                     r = store.write("L4", l4, {})
  418|                     _tally(r)
  419|                     if r.preserved:
  420|                         written["L4"] += 1
  421|                     risk = abs(float(l4["entry_px"]) - float(l4["sl_px"]))
  422|                     pending_l5 = {
  423|                         "l4": l4,
  424|                         "open_i": i,
  425|                         "entry_px": l4["entry_px"],
  426|                         "risk": risk,
  427|                         "direction": l4["direction"],
  428|                         "mfe": 0.0,
  429|                         "mae": 0.0,
  430|                     }
  431|                     _update_path(pending_l5, rec)
  432|             if i % 5000 == 0:
  433|                 _progress(
  434|                     f"L3 {i}/{len(l0_recs)} occ={written['L3_OCCUPANCY']} "
  435|                     f"events={written['L3_EVENT']} L4={written['L4']} "
  436|                     f"L5={written['L5']} crt_err={crt_candle_errors}"
  437|                 )
  438|     except Exception as exc:  # noqa: BLE001
  439|         errors.append(f"L3/L4/L5 writer: {type(exc).__name__}: {exc}")
  440| 
  441|     # ── QUERY (Identity Check only) ───────────────────────────────────
  442|     _progress("QUERY Identity Check scan")
  443|     store.close()
  444|     store = IdentityStore(store_root)
  445|     q = IdentityQuery(store)
  446|     queried = {}
  447|     scan_status = {STATUS_UNIDENTIFIED: 0, STATUS_IDENTITY_MISMATCH: 0, STATUS_IDENTITY_INCOMPLETE: 0}
  448|     preserved_events: list = []
  449|     for layer in ("L0", "L1", "L2", "L3_OCCUPANCY", "L3_EVENT", "L4", "L5"):
  450|         _progress(f"QUERY scan {layer}")
  451|         results = q.scan_checked(layer)
  452|         kept = [cr.record for cr in results if cr.preserved and cr.record is not None]
  453|         queried[layer] = len(kept)
  454|         _progress(f"QUERY {layer} preserved={len(kept)} of {len(results)}")
  455|         if layer == "L3_EVENT":
  456|             preserved_events = kept
  457|         for cr in results:
  458|             if cr.status in scan_status:
  459|                 scan_status[cr.status] += 1
  460| 
  461|     events = preserved_events
  462|     reset_present = any(e.get("event_kind") == "RESET" for e in events)
  463|     transitions = any(e.get("event_kind") == "STATE_TRANSITION" for e in events)
  464|     series = store.read_event_series(events) if events else None
  465|     incomplete_series = (
  466|         series is not None and series.status == STATUS_IDENTITY_INCOMPLETE
  467|     )
  468| 
  469|     mismatch = scan_status[STATUS_IDENTITY_MISMATCH] + write_fail[STATUS_IDENTITY_MISMATCH]
  470|     recoverable = all(
  471|         queried[layer] == written[layer]
  472|         for layer in written
  473|         if written[layer] > 0
  474|     )
  475|     l0_l5_recoverable = recoverable and written["L0"] > 0
  476|     # L5 may be 0 (no closed outcomes in this shadow). Gate names L0–L5 recoverable
  477|     # of what was written. L5=0 is recorded, not silently filled.
  478| 
  479|     cert_pass = (
  480|         l0_l5_recoverable
  481|         and mismatch == 0
  482|         and (reset_present if transitions else True)
  483|         and not incomplete_series
  484|     )
  485| 
  486|     report = {
  487|         "gate": "XAUUSD_IDENTITY_CERTIFICATION",
  488|         "status": "PASS" if cert_pass else "FAIL",
  489|         "production_approved": False,
  490|         "corpus_path": str(corpus_path).replace("\\", "/"),
  491|         "corpus_sha256": corpus_sha,
  492|         "corpus_rows": len(rows),
  493|         "written": written,
  494|         "queried_preserved": queried,
  495|         "RESET_events_present": bool(reset_present),
  496|         "UNIDENTIFIED": scan_status[STATUS_UNIDENTIFIED] + write_fail[STATUS_UNIDENTIFIED],
  497|         "IDENTITY_INCOMPLETE": int(incomplete_series) + write_fail[STATUS_IDENTITY_INCOMPLETE],
  498|         "IDENTITY_MISMATCH": mismatch,
  499|         "write_fail": write_fail,
  500|         "scan_fail": scan_status,
  501|         "recoverable_written_layers": recoverable,
  502|         "crt_candle_errors": crt_candle_errors,
  503|         "crt_candle_error_sample": crt_candle_error_sample,
  504|         "engine_event_kinds": engine_event_kinds,
  505|         "occupancy_states": occupancy_states,
  506|         "crt_config": crt_config_meta,
  507|         "skipped_events_missing_from_to": skipped_events_missing_from_to,
  508|         "errors": errors,
  509|         "notes": [
  510|             "WRITE used FeaturePipeline / FeatureStateEncoder / CRTEngine as producers.",
  511|             "QUERY used IdentityQuery / Identity Check only.",
  512|             "L5 written on engine close (STOPPED/TP2/STOPPED_STRUCTURAL/ABORTED) under named backtest_ledger + none_gross + engine_intrabar. Missing cost/fill is not defaulted.",
  513|             (
  514|                 "2-year mt5 corpus run."
  515|                 if len(rows) > 10_000
  516|                 else "1-month corpus first; 2-year corpus is not this run."
  517|             ),
  518|             "L3 WRITE uses ACTIVE_VERSION CRTConfig + HTFBuilder clock + initialise_range (BacktestRunner path). Isolated process_candle(htf_id='') stays RANGE.",
  519|             "Not production. Not live-spine. Grants no G001.",
  520|         ],
  521|     }
  522|     return report
STUBS (callees outside this flow - signature + first docstring line only)
- identity.certify:render_report  src/identity/certify.py:525  `def render_report(report: dict[str, Any]) -> str:`
- data_ingestion.corpus_store:load  src/data_ingestion/corpus_store.py:707  `def load(`  - Return THE authoritative corpus for `path` (see the block comment above).
- identity.certify:_progress  src/identity/certify.py:40  `def _progress(msg: str) -> None:`
- identity.certify:_ts_iso  src/identity/certify.py:33  `def _ts_iso(raw: str) -> str:`
- identity.certify:_quiet_producers  src/identity/certify.py:71  `def _quiet_producers() -> None:`
- features.feature_pipeline:FeaturePipeline.__init__  src/features/feature_pipeline.py:443  `def __init__(`
- identity.hashes:feature_order_hash  src/identity/hashes.py:35  `def feature_order_hash(names: Sequence[str]) -> str:`  - SHA-256[:16] of ordered names. Matches identity contract / feature_schema algorithm
- features.feature_states:FeatureStateEncoder.__init__  src/features/feature_states.py:68  `def __init__(self, ontology: dict | None = None):`
- config_layer.production_config:get_prod_config  src/config_layer/production_config.py:272  `def get_prod_config(instrument: str) -> CRTConfig:`  - Build the production CRTConfig for the given instrument.
- config_layer.crt_config_provenance:get_provenance  src/config_layer/crt_config_provenance.py:129  `def get_provenance(cfg: CRTConfig) -> CRTConfigProvenance:`  - Return provenance or UNKNOWN if never stamped (this process).
- config_layer.production_config:get_prod_section  src/config_layer/production_config.py:490  `def get_prod_section(section: str, version: Optional[str] = None) -> dict:`  - Return a raw dict section from the production config JSON.
- runtime.crt_bar_driver:HTFBuilder.__init__  src/runtime/crt_bar_driver.py:42  `def __init__(self, candles_per_htf: int, instrument: str = "UNKNOWN", *,`
TRIVIAL (omitted, <= 4 lines): IdentityStore._layer_path

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.classify[4], ?.from_prod_config[33], ?.from_production[2], ?.push[6], ?.records[7], ?.sha256[2], ?.spec[3], config_layer.crt_engine_v2.Candle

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


============================== PACKET B-0121 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0121 (tier B) - root identity.certify:main
- Intended behaviour (spec):
  [identity] (authority: src/identity/{check,store,hashes,query,certify}.py module docstrings; docs/governance/CANONICAL_LAYER_IDENTITY_CONTRACT.md, STORAGE_PRESERVATION_CONTRACT.md, PHYSICAL_STORAGE_ARCHITECTURE.md (all CLOSED/FROZEN v1.0.0); CLAUDE.md invariant RECOMPUTE != RECOVER)
  - Identity Check is the ONLY legal load path; hash comparison uses caller-supplied Class A snapshot bytes, never HEAD declarations.
  - A missing cost_model_id / fill_model_id / walk_kernel is UNIDENTIFIED, never a default.
  - Store is append-only; the writer will not emit a Class B record without the Class A snapshot the Identity Check requires; the reader returns PRESERVED records only.
  - Identity hash algorithms are frozen in the identity contract, not imported from HEAD schema.
  - Query joins are field equality of copied primary keys after Identity Check; no recompute of L1/L2 from L0, no folding occupancy from events, no import of feature_pipeline / encoder / crt_engine.
  - certify.py is SHADOW XAUUSD certification only: write-time producers may run there, query-time uses IdentityQuery only; not production, grants no G001.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _fail -> _closed -> _check_l1 [i] -> _check_l2 [i] -> _check_l3_occupancy [i] -> _l3_common -> _check_l3_event [i] -> _check_l4 [i]
- Called from: identity.check:_check_l0, identity.check:_check_l5, identity.check:_need, identity.check:identity_check, identity.check:identity_check_event_series

CODE (only these functions are under review; STUBS are context only)
### identity.check:_check_l1  (src/identity/check.py:134-163)
  134| def _check_l1(record: Mapping[str, Any], snaps: Mapping[str, bytes]) -> CheckResult:
  135|     bad = _need(record, L0_PK + ("schema_version", "FEATURE_ORDER_HASH", "feature_dim", "values"), "L1")
  136|     if bad:
  137|         return bad
  138|     bad = _closed(record["schema_version"], SCHEMA_VERSIONS, "schema_version", "L1")
  139|     if bad:
  140|         return bad
  141|     values = record["values"]
  142|     if not isinstance(values, list):
  143|         return _fail("L1", STATUS_UNIDENTIFIED, "values must be a list")
  144|     dim = int(record["feature_dim"])
  145|     if len(values) != dim:
  146|         return _fail("L1", STATUS_IDENTITY_MISMATCH, f"len(values)={len(values)} != feature_dim={dim}")
  147|     expected_dim = SCHEMA_DIM.get(record["schema_version"])
  148|     if expected_dim is not None and dim != expected_dim:
  149|         return _fail("L1", STATUS_IDENTITY_MISMATCH, f"feature_dim={dim} != family dim {expected_dim}")
  150|     names = record.get("feature_names")
  151|     order_bytes = snaps.get("feature_order")
  152|     if order_bytes is None and not names:
  153|         return _fail("L1", STATUS_UNIDENTIFIED, "feature_order snapshot absent; cannot validate FEATURE_ORDER_HASH")
  154|     if names is None and order_bytes is not None:
  155|         names = json.loads(order_bytes.decode())
  156|     if not isinstance(names, list):
  157|         return _fail("L1", STATUS_UNIDENTIFIED, "feature_names must be a list")
  158|     computed = feature_order_hash([str(n) for n in names])
  159|     if computed != record["FEATURE_ORDER_HASH"]:
  160|         return _fail("L1", STATUS_IDENTITY_MISMATCH, "FEATURE_ORDER_HASH does not match stored name order")
  161|     if len(names) != dim:
  162|         return _fail("L1", STATUS_IDENTITY_MISMATCH, "feature_names length != feature_dim")
  163|     return CheckResult(status=STATUS_PRESERVED, layer="L1", record=dict(record))

### identity.check:_check_l2  (src/identity/check.py:166-176)
  166| def _check_l2(record: Mapping[str, Any], snaps: Mapping[str, bytes]) -> CheckResult:
  167|     bad = _need(record, L0_PK + ("fm_id", "ontology_states_hash", "state"), "L2")
  168|     if bad:
  169|         return bad
  170|     block = snaps.get("states")
  171|     if block is None:
  172|         return _fail("L2", STATUS_UNIDENTIFIED, "states snapshot absent; cannot validate ontology_states_hash")
  173|     digest = sha256_bytes(block)
  174|     if digest != record["ontology_states_hash"]:
  175|         return _fail("L2", STATUS_IDENTITY_MISMATCH, "ontology_states_hash does not match states snapshot")
  176|     return CheckResult(status=STATUS_PRESERVED, layer="L2", record=dict(record))

### identity.check:_check_l3_occupancy  (src/identity/check.py:192-207)
  192| def _check_l3_occupancy(record: Mapping[str, Any], snaps: Mapping[str, bytes]) -> CheckResult:
  193|     bad = _l3_common(record, "L3_OCCUPANCY")
  194|     if bad:
  195|         return bad
  196|     if not record.get("state"):
  197|         return _fail("L3_OCCUPANCY", STATUS_UNIDENTIFIED, "missing occupancy state")
  198|     legal = EXECUTION_TF_STATES if record["track_id"] == "execution_tf" else PARENT_TF_STATES
  199|     bad = _closed(record["state"], legal, "state", "L3_OCCUPANCY")
  200|     if bad:
  201|         return bad
  202|     topo = snaps.get("topology")
  203|     if topo is None:
  204|         return _fail("L3_OCCUPANCY", STATUS_UNIDENTIFIED, "topology snapshot absent; cannot validate topology_id")
  205|     if sha256_bytes(topo) != record["topology_id"]:
  206|         return _fail("L3_OCCUPANCY", STATUS_IDENTITY_MISMATCH, "topology_id does not match topology snapshot")
  207|     return CheckResult(status=STATUS_PRESERVED, layer="L3_OCCUPANCY", record=dict(record))

### identity.check:_l3_common  (src/identity/check.py:179-189)
  179| def _l3_common(record: Mapping[str, Any], layer: str) -> CheckResult | None:
  180|     bad = _need(record, L0_PK + ("producer_id", "topology_id", "track_id"), layer)
  181|     if bad:
  182|         return bad
  183|     bad = _closed(record["producer_id"], PRODUCER_IDS, "producer_id", layer)
  184|     if bad:
  185|         return bad
  186|     bad = _closed(record["track_id"], TRACK_IDS, "track_id", layer)
  187|     if bad:
  188|         return bad
  189|     return None

### identity.check:_check_l3_event  (src/identity/check.py:210-223)
  210| def _check_l3_event(record: Mapping[str, Any], snaps: Mapping[str, bytes]) -> CheckResult:
  211|     bad = _l3_common(record, "L3_EVENT")
  212|     if bad:
  213|         return bad
  214|     bad = _need(record, ("state_from", "state_to", "event_kind"), "L3_EVENT")
  215|     if bad:
  216|         return bad
  217|     bad = _closed(record["event_kind"], EVENT_KINDS, "event_kind", "L3_EVENT")
  218|     if bad:
  219|         return bad
  220|     topo = snaps.get("topology")
  221|     if topo is not None and sha256_bytes(topo) != record["topology_id"]:
  222|         return _fail("L3_EVENT", STATUS_IDENTITY_MISMATCH, "topology_id does not match topology snapshot")
  223|     return CheckResult(status=STATUS_PRESERVED, layer="L3_EVENT", record=dict(record))

### identity.check:_check_l4  (src/identity/check.py:226-243)
  226| def _check_l4(record: Mapping[str, Any], snaps: Mapping[str, bytes]) -> CheckResult:
  227|     keys = L0_PK + ("direction", "entry_px", "sl_px", "geometry_kind", "geometry_schema")
  228|     bad = _need(record, keys, "L4")
  229|     if bad:
  230|         return bad
  231|     bad = _closed(record["direction"], DIRECTIONS, "direction", "L4")
  232|     if bad:
  233|         return bad
  234|     bad = _closed(record["geometry_kind"], GEOMETRY_KINDS, "geometry_kind", "L4")
  235|     if bad:
  236|         return bad
  237|     bad = _closed(record["geometry_schema"], GEOMETRY_SCHEMAS, "geometry_schema", "L4")
  238|     if bad:
  239|         return bad
  240|     if record["geometry_kind"] == "detection_stream":
  241|         # identifiable, but not loadable as engine_trade — still a valid L4 of that kind
  242|         pass
  243|     return CheckResult(status=STATUS_PRESERVED, layer="L4", record=dict(record))
STUBS (callees outside this flow - signature + first docstring line only)
- identity.check:_need  src/identity/check.py:59  `def _need(record: Mapping[str, Any], keys: Sequence[str], layer: str) -> CheckResult | None:`
- identity.hashes:feature_order_hash  src/identity/hashes.py:35  `def feature_order_hash(names: Sequence[str]) -> str:`  - SHA-256[:16] of ordered names. Matches identity contract / feature_schema algorithm
- identity.hashes:sha256_bytes  src/identity/hashes.py:23  `def sha256_bytes(data: bytes) -> str:`
TRIVIAL (omitted, <= 4 lines): _fail, _closed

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


============================== PACKET B-0122 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0122 (tier B) - root identity.certify:main
- Intended behaviour (spec):
  [identity] (authority: src/identity/{check,store,hashes,query,certify}.py module docstrings; docs/governance/CANONICAL_LAYER_IDENTITY_CONTRACT.md, STORAGE_PRESERVATION_CONTRACT.md, PHYSICAL_STORAGE_ARCHITECTURE.md (all CLOSED/FROZEN v1.0.0); CLAUDE.md invariant RECOMPUTE != RECOVER)
  - Identity Check is the ONLY legal load path; hash comparison uses caller-supplied Class A snapshot bytes, never HEAD declarations.
  - A missing cost_model_id / fill_model_id / walk_kernel is UNIDENTIFIED, never a default.
  - Store is append-only; the writer will not emit a Class B record without the Class A snapshot the Identity Check requires; the reader returns PRESERVED records only.
  - Identity hash algorithms are frozen in the identity contract, not imported from HEAD schema.
  - Query joins are field equality of copied primary keys after Identity Check; no recompute of L1/L2 from L0, no folding occupancy from events, no import of feature_pipeline / encoder / crt_engine.
  - certify.py is SHADOW XAUUSD certification only: write-time producers may run there, query-time uses IdentityQuery only; not production, grants no G001.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _check_l5 -> IdentityStore.put_snapshot [i] -> IdentityStore.bind [i] -> IdentityQuery.scan_checked [i] -> IdentityStore.read_event_series [i] -> identity_check_event_series -> render_report [i]
- Called from: identity.certify:main, identity.certify:run_certification, identity.check:identity_check, identity.query:IdentityQuery.at_l0, identity.query:IdentityQuery.preserved

CODE (only these functions are under review; STUBS are context only)
### identity.check:_check_l5  (src/identity/check.py:246-264)
  246| def _check_l5(record: Mapping[str, Any], snaps: Mapping[str, bytes]) -> CheckResult:
  247|     l4 = _check_l4(record, snaps)
  248|     if not l4.preserved:
  249|         return CheckResult(status=l4.status, layer="L5", reasons=("L4 parent " + "; ".join(l4.reasons),), record=None)
  250|     bad = _need(record, ("walk_kernel", "cost_model_id", "fill_model_id") + L5_PAYLOAD, "L5")
  251|     if bad:
  252|         return bad
  253|     bad = _closed(record["walk_kernel"], WALK_KERNELS, "walk_kernel", "L5")
  254|     if bad:
  255|         return bad
  256|     bad = _closed(record["cost_model_id"], COST_MODEL_IDS, "cost_model_id", "L5")
  257|     if bad:
  258|         return bad
  259|     bad = _closed(record["fill_model_id"], FILL_MODEL_IDS, "fill_model_id", "L5")
  260|     if bad:
  261|         return bad
  262|     if record["geometry_kind"] == "detection_stream" and record["walk_kernel"] == "backtest_ledger":
  263|         return _fail("L5", STATUS_UNIDENTIFIED, "CONTAMINATED: detection_stream cannot bind as backtest_ledger")
  264|     return CheckResult(status=STATUS_PRESERVED, layer="L5", record=dict(record))

### identity.store:IdentityStore.put_snapshot  (src/identity/store.py:93-105)
   93|     def put_snapshot(self, kind: str, data: bytes) -> str:
   94|         digest = sha256_bytes(data)
   95|         dest = self.objects / digest
   96|         if dest.exists():
   97|             if digest not in self._verified_digests:
   98|                 if dest.read_bytes() != data:
   99|                     dest.write_bytes(data)
  100|                 self._verified_digests.add(digest)
  101|         else:
  102|             dest.write_bytes(data)
  103|             self._verified_digests.add(digest)
  104|         self._snap_cache[digest] = data
  105|         return digest

### identity.store:IdentityStore.bind  (src/identity/store.py:118-127)
  118|     def bind(self, layer: str, record: Mapping[str, Any], snapshot_digests: Mapping[str, str]) -> None:
  119|         line = json.dumps({
  120|             "layer": layer,
  121|             "pk": list(_pk_tuple(layer, record)),
  122|             "snapshots": dict(snapshot_digests),
  123|         }, sort_keys=True)
  124|         if self._bindings_fh is None:
  125|             self._bindings_fh = self.bindings_path.open("a", encoding="utf-8")
  126|         self._bindings_fh.write(line + "\n")
  127|         self._bindings_index[(layer, tuple(_pk_tuple(layer, record)))] = dict(snapshot_digests)

### identity.check:identity_check_event_series  (src/identity/check.py:97-112)
   97| def identity_check_event_series(events: Sequence[Mapping[str, Any]]) -> CheckResult:
   98|     """Fold-completeness on a stored event series. Does not produce occupancy."""
   99|     if not events:
  100|         return _fail("L3_EVENT", STATUS_UNIDENTIFIED, "empty event series")
  101|     kinds = {e.get("event_kind") for e in events}
  102|     if "STATE_TRANSITION" in kinds and "RESET" not in kinds:
  103|         return _fail(
  104|             "L3_EVENT",
  105|             STATUS_IDENTITY_INCOMPLETE,
  106|             "STATE_TRANSITION present and RESET absent",
  107|         )
  108|     for ev in events:
  109|         r = identity_check("L3_EVENT", ev, snapshots={})
  110|         if not r.preserved:
  111|             return r
  112|     return CheckResult(status=STATUS_PRESERVED, layer="L3_EVENT", reasons=("series complete",), record=None)

### identity.certify:render_report  (src/identity/certify.py:525-613)
  525| def render_report(report: dict[str, Any]) -> str:
  526|     w, q = report["written"], report["queried_preserved"]
  527|     shadow = "2-year shadow" if int(report.get("corpus_rows") or 0) > 10_000 else "1-month shadow"
  528|     lines = [
  529|         f"# XAUUSD Identity Certification ({shadow})",
  530|         "",
  531|         f"**Gate:** `{report['gate']}`",
  532|         f"**Status:** **{report['status']}**",
  533|         f"**Production approved:** {report['production_approved']}",
  534|         f"**Corpus:** `{report['corpus_path']}`",
  535|         f"**corpus_sha256:** `{report['corpus_sha256']}`",
  536|         f"**Rows:** {report['corpus_rows']}",
  537|         "",
  538|         "| Check | Required | Result |",
  539|         "|---|---|---|",
  540|         f"| L0 identities written | Count | {w['L0']} |",
  541|         f"| L1 identities written | Count | {w['L1']} |",
  542|         f"| L2 identities written | Count | {w['L2']} |",
  543|         f"| L3 occupancies written | Count | {w['L3_OCCUPANCY']} |",
  544|         f"| L3 events written | Count | {w['L3_EVENT']} |",
  545|         f"| RESET events present | YES/NO | {'YES' if report['RESET_events_present'] else 'NO'} |",
  546|         f"| L4 geometries written | Count | {w['L4']} |",
  547|         f"| L5 outcomes written | Count | {w['L5']} |",
  548|         f"| UNIDENTIFIED records | Count | {report['UNIDENTIFIED']} |",
  549|         f"| IDENTITY_INCOMPLETE records | Count | {report['IDENTITY_INCOMPLETE']} |",
  550|         f"| IDENTITY_MISMATCH records | Count | {report['IDENTITY_MISMATCH']} |",
  551|         f"| CRT process_candle errors (isolated) | Count | {report.get('crt_candle_errors', 0)} |",
  552|         f"| Query PRESERVED L0 | Count | {q['L0']} |",
  553|         f"| Query PRESERVED L1 | Count | {q['L1']} |",
  554|         f"| Query PRESERVED L2 | Count | {q['L2']} |",
  555|         f"| Query PRESERVED L3 occupancy | Count | {q['L3_OCCUPANCY']} |",
  556|         f"| Query PRESERVED L3 events | Count | {q['L3_EVENT']} |",
  557|         f"| Query PRESERVED L4 | Count | {q['L4']} |",
  558|         f"| Query PRESERVED L5 | Count | {q['L5']} |",
  559|         "",
  560|         "## Gate (not production)",
  561|         "",
  562|         "```text",
  563|         "L0–L5 recoverable via IdentityQuery  (of what was written)",
  564|         "No recompute path on QUERY",
  565|         "No HEAD dependency on QUERY",
  566|         "No identity mismatch",
  567|         "```",
  568|         "",
  569|         f"**Certification:** {report['status']}",
  570|         "**Production Approved:** NO (gate requires this report; promotion is a separate authorization).",
  571|         "",
  572|         "## Errors",
  573|         "",
  574|     ]
  575|     if report["errors"]:
  576|         for e in report["errors"]:
  577|             lines.append(f"- {e}")
  578|     else:
  579|         lines.append("- none")
  580|     samples = report.get("crt_candle_error_sample") or []
  581|     if samples:
  582|         lines.append("")
  583|         lines.append("CRT per-bar errors (sample, isolated — occupancy still written):")
  584|         for s in samples:
  585|             lines.append(f"- {s}")
  586|     crt_meta = report.get("crt_config") or {}
  587|     if crt_meta:
  588|         lines.append("")
  589|         lines.append(
  590|             f"CRTConfig: version=`{crt_meta.get('version')}` "
  591|             f"mode=`{crt_meta.get('mode')}` instrument=`{crt_meta.get('instrument')}`"
  592|         )
  593|     occ = report.get("occupancy_states") or {}
  594|     if occ:
  595|         lines.append("")
  596|         lines.append("L3 occupancy state histogram:")
  597|         for k, n in sorted(occ.items(), key=lambda kv: (-kv[1], kv[0])):
  598|             lines.append(f"- {k}: {n}")
  599|     kinds = report.get("engine_event_kinds") or {}
  600|     if kinds:
  601|         lines.append("")
  602|         lines.append("Engine event_log kinds (raw, before identity write):")
  603|         for k, n in sorted(kinds.items()):
  604|             lines.append(f"- {k}: {n}")
  605|     skipped = report.get("skipped_events_missing_from_to") or 0
  606|     if skipped:
  607|         lines.append("")
  608|         lines.append(f"STATE_TRANSITION/RESET skipped (empty from/to): {skipped}")
  609|     lines.extend(["", "## Notes", ""])
  610|     for n in report["notes"]:
  611|         lines.append(f"- {n}")
  612|     lines.append("")
  613|     return "\n".join(lines)
STUBS (callees outside this flow - signature + first docstring line only)
- identity.check:_check_l4  src/identity/check.py:226  `def _check_l4(record: Mapping[str, Any], snaps: Mapping[str, bytes]) -> CheckResult:`
- identity.check:_need  src/identity/check.py:59  `def _need(record: Mapping[str, Any], keys: Sequence[str], layer: str) -> CheckResult | None:`
- identity.check:_closed  src/identity/check.py:66  `def _closed(value: Any, allowed: frozenset, name: str, layer: str) -> CheckResult | None:`
- identity.check:_fail  src/identity/check.py:55  `def _fail(layer: str, status: str, *reasons: str) -> CheckResult:`
- identity.hashes:sha256_bytes  src/identity/hashes.py:23  `def sha256_bytes(data: bytes) -> str:`
- identity.store:_pk_tuple  src/identity/store.py:17  `def _pk_tuple(layer: str, record: Mapping[str, Any]) -> tuple:`
- identity.check:identity_check  src/identity/check.py:72  `def identity_check(`  - Store→Load→Identity Check. snapshots keyed by kind (corpus/feature_order/states/topology).
TRIVIAL (omitted, <= 4 lines): IdentityQuery.scan_checked, IdentityStore.read_event_series

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.scan[2]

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


============================== PACKET B-0124 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0124 (tier B) - root identity.certify:main
- Intended behaviour (spec):
  [identity] (authority: src/identity/{check,store,hashes,query,certify}.py module docstrings; docs/governance/CANONICAL_LAYER_IDENTITY_CONTRACT.md, STORAGE_PRESERVATION_CONTRACT.md, PHYSICAL_STORAGE_ARCHITECTURE.md (all CLOSED/FROZEN v1.0.0); CLAUDE.md invariant RECOMPUTE != RECOVER)
  - Identity Check is the ONLY legal load path; hash comparison uses caller-supplied Class A snapshot bytes, never HEAD declarations.
  - A missing cost_model_id / fill_model_id / walk_kernel is UNIDENTIFIED, never a default.
  - Store is append-only; the writer will not emit a Class B record without the Class A snapshot the Identity Check requires; the reader returns PRESERVED records only.
  - Identity hash algorithms are frozen in the identity contract, not imported from HEAD schema.
  - Query joins are field equality of copied primary keys after Identity Check; no recompute of L1/L2 from L0, no folding occupancy from events, no import of feature_pipeline / encoder / crt_engine.
  - certify.py is SHADOW XAUUSD certification only: write-time producers may run there, query-time uses IdentityQuery only; not production, grants no G001.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): build_l5_record -> IdentityQuery.__init__ [i] -> IdentityStore.write_l5_outcome [i] -> IdentityStore.write -> round_px -> identity_check -> _check_l0 -> _need
- Called from: identity.certify:run_certification, identity.check:_check_l1, identity.check:_check_l2, identity.check:_check_l3_event, identity.check:_check_l4

CODE (only these functions are under review; STUBS are context only)
### identity.outcome:build_l5_record  (src/identity/outcome.py:29-74)
   29| def build_l5_record(
   30|     l4: Mapping[str, Any],
   31|     *,
   32|     walk_kernel: str,
   33|     cost_model_id: str,
   34|     fill_model_id: str,
   35|     y_R_gross: float,
   36|     mfe: float,
   37|     mae: float,
   38|     duration_bars: int,
   39|     exit_reason: str,
   40| ) -> dict[str, Any]:
   41|     """Assemble a Class B L5 record. Frozen PK = L4 PK + walk + cost + fill.
   42| 
   43|     Raises L5WriteError instead of substituting a default cost/fill/walk.
   44|     """
   45|     if not walk_kernel:
   46|         raise L5WriteError("walk_kernel must be explicitly declared; not inferred")
   47|     if not cost_model_id:
   48|         raise L5WriteError("cost_model_id cannot be null, empty, or inferred")
   49|     if not fill_model_id:
   50|         raise L5WriteError("fill_model_id cannot be null, empty, or inferred")
   51|     if walk_kernel not in WALK_KERNELS:
   52|         raise L5WriteError(f"walk_kernel={walk_kernel!r} not in closed vocabulary")
   53|     if cost_model_id not in COST_MODEL_IDS:
   54|         raise L5WriteError(f"cost_model_id={cost_model_id!r} not in closed vocabulary")
   55|     if fill_model_id not in FILL_MODEL_IDS:
   56|         raise L5WriteError(f"fill_model_id={fill_model_id!r} not in closed vocabulary")
   57|     if not exit_reason:
   58|         raise L5WriteError("exit_reason must be the engine close token, not empty")
   59|     missing_l4 = [k for k in L0_PK + L4_EXTRA if l4.get(k) in (None, "")]
   60|     if missing_l4:
   61|         raise L5WriteError(f"L4 PK incomplete: {missing_l4}")
   62|     rec = {k: l4[k] for k in L0_PK + L4_EXTRA}
   63|     rec["walk_kernel"] = walk_kernel
   64|     rec["cost_model_id"] = cost_model_id
   65|     rec["fill_model_id"] = fill_model_id
   66|     rec["y_R_gross"] = float(y_R_gross)
   67|     rec["mfe"] = float(mfe)
   68|     rec["mae"] = float(mae)
   69|     rec["duration_bars"] = int(duration_bars)
   70|     rec["exit_reason"] = str(exit_reason)
   71|     for key in L5_BASIS + L5_PAYLOAD:
   72|         if rec.get(key) in (None, ""):
   73|             raise L5WriteError(f"missing required L5 field {key}")
   74|     return rec

### identity.store:IdentityStore.write_l5_outcome  (src/identity/store.py:164-179)
  164|     def write_l5_outcome(
  165|         self,
  166|         record: dict[str, Any],
  167|         snapshots: Mapping[str, bytes] | None = None,
  168|     ) -> CheckResult:
  169|         """Write an L5 Class B record. Missing walk/cost/fill is UNIDENTIFIED, not defaulted."""
  170|         rec = dict(record)
  171|         for key in L5_BASIS:
  172|             if rec.get(key) in (None, ""):
  173|                 return CheckResult(
  174|                     status=STATUS_UNIDENTIFIED,
  175|                     layer="L5",
  176|                     reasons=(f"{key} missing; HEAD default is illegal",),
  177|                     record=None,
  178|                 )
  179|         return self.write("L5", rec, snapshots or {})

### identity.store:IdentityStore.write  (src/identity/store.py:129-162)
  129|     def write(self, layer: str, record: dict[str, Any], snapshots: Mapping[str, bytes]) -> CheckResult:
  130|         """Persist Class A then Class B then Class C. Refuses PK reuse. Does not infer fields."""
  131|         rec = dict(record)
  132|         for key in ("entry_px", "sl_px"):
  133|             if key in rec and rec[key] is not None:
  134|                 rec[key] = round_px(rec[key])
  135|         if layer == "L1" and "feature_names" in rec and "FEATURE_ORDER_HASH" not in rec:
  136|             rec["FEATURE_ORDER_HASH"] = feature_order_hash([str(n) for n in rec["feature_names"]])
  137|         probe = identity_check(layer, rec, snapshots=snapshots)
  138|         if not probe.preserved:
  139|             return probe
  140|         key = (layer, _pk_tuple(layer, rec))
  141|         if key in self._pk_seen:
  142|             return CheckResult(
  143|                 status=STATUS_UNIDENTIFIED,
  144|                 layer=layer,
  145|                 reasons=("PK reuse forbidden",),
  146|                 record=None,
  147|             )
  148|         digests: dict[str, str] = {}
  149|         for kind, blob in snapshots.items():
  150|             digests[kind] = self.put_snapshot(kind, blob)
  151|         fh = self._record_fhs.get(layer)
  152|         if fh is None:
  153|             fh = self._layer_path(layer).open("a", encoding="utf-8")
  154|             self._record_fhs[layer] = fh
  155|         fh.write(json.dumps(rec, sort_keys=True, default=str) + "\n")
  156|         if len(self._pk_seen) % 2000 == 0:
  157|             fh.flush()
  158|             if self._bindings_fh is not None:
  159|                 self._bindings_fh.flush()
  160|         self.bind(layer, rec, digests)
  161|         self._pk_seen.add(key)
  162|         return CheckResult(status=STATUS_PRESERVED, layer=layer, record=rec)

### identity.check:identity_check  (src/identity/check.py:72-94)
   72| def identity_check(
   73|     layer: str,
   74|     record: Mapping[str, Any],
   75|     *,
   76|     snapshots: Mapping[str, bytes] | None = None,
   77| ) -> CheckResult:
   78|     """Store→Load→Identity Check. snapshots keyed by kind (corpus/feature_order/states/topology)."""
   79|     snaps = snapshots or {}
   80|     if layer == "L0":
   81|         return _check_l0(record, snaps)
   82|     if layer == "L1":
   83|         return _check_l1(record, snaps)
   84|     if layer == "L2":
   85|         return _check_l2(record, snaps)
   86|     if layer == "L3_OCCUPANCY":
   87|         return _check_l3_occupancy(record, snaps)
   88|     if layer == "L3_EVENT":
   89|         return _check_l3_event(record, snaps)
   90|     if layer == "L4":
   91|         return _check_l4(record, snaps)
   92|     if layer == "L5":
   93|         return _check_l5(record, snaps)
   94|     return _fail(layer, STATUS_UNIDENTIFIED, f"unknown layer {layer!r}")

### identity.check:_check_l0  (src/identity/check.py:115-131)
  115| def _check_l0(record: Mapping[str, Any], snaps: Mapping[str, bytes]) -> CheckResult:
  116|     bad = _need(record, L0_PK, "L0")
  117|     if bad:
  118|         return bad
  119|     bad = _closed(record["timeframe"], TIMEFRAMES, "timeframe", "L0")
  120|     if bad:
  121|         return bad
  122|     for k in L0_PAYLOAD:
  123|         if k not in record:
  124|             return _fail("L0", STATUS_UNIDENTIFIED, f"missing payload {k}")
  125|     corpus = snaps.get("corpus")
  126|     if corpus is None:
  127|         return _fail("L0", STATUS_UNIDENTIFIED, "corpus snapshot bytes absent; cannot validate corpus_sha256")
  128|     digest = sha256_bytes(corpus)
  129|     if digest != record["corpus_sha256"]:
  130|         return _fail("L0", STATUS_IDENTITY_MISMATCH, "corpus_sha256 does not match snapshot bytes")
  131|     return CheckResult(status=STATUS_PRESERVED, layer="L0", record=dict(record))
STUBS (callees outside this flow - signature + first docstring line only)
- identity.hashes:feature_order_hash  src/identity/hashes.py:35  `def feature_order_hash(names: Sequence[str]) -> str:`  - SHA-256[:16] of ordered names. Matches identity contract / feature_schema algorithm
- identity.store:_pk_tuple  src/identity/store.py:17  `def _pk_tuple(layer: str, record: Mapping[str, Any]) -> tuple:`
- identity.store:IdentityStore.put_snapshot  src/identity/store.py:93  `def put_snapshot(self, kind: str, data: bytes) -> str:`
- identity.store:IdentityStore._layer_path  src/identity/store.py:90  `def _layer_path(self, layer: str) -> Path:`
- identity.store:IdentityStore.bind  src/identity/store.py:118  `def bind(self, layer: str, record: Mapping[str, Any], snapshot_digests: Mapping[str, str]) -> None:`
- identity.check:_check_l1  src/identity/check.py:134  `def _check_l1(record: Mapping[str, Any], snaps: Mapping[str, bytes]) -> CheckResult:`
- identity.check:_check_l2  src/identity/check.py:166  `def _check_l2(record: Mapping[str, Any], snaps: Mapping[str, bytes]) -> CheckResult:`
- identity.check:_check_l3_occupancy  src/identity/check.py:192  `def _check_l3_occupancy(record: Mapping[str, Any], snaps: Mapping[str, bytes]) -> CheckResult:`
- identity.check:_check_l3_event  src/identity/check.py:210  `def _check_l3_event(record: Mapping[str, Any], snaps: Mapping[str, bytes]) -> CheckResult:`
- identity.check:_check_l4  src/identity/check.py:226  `def _check_l4(record: Mapping[str, Any], snaps: Mapping[str, bytes]) -> CheckResult:`
- identity.check:_check_l5  src/identity/check.py:246  `def _check_l5(record: Mapping[str, Any], snaps: Mapping[str, bytes]) -> CheckResult:`
- identity.check:_fail  src/identity/check.py:55  `def _fail(layer: str, status: str, *reasons: str) -> CheckResult:`
TRIVIAL (omitted, <= 4 lines): IdentityQuery.__init__, round_px, _need

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
identity.check.CheckResult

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


============================== PACKET B-0126 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0126 (tier B) - root identity.certify:main
- Intended behaviour (spec):
  [identity] (authority: src/identity/{check,store,hashes,query,certify}.py module docstrings; docs/governance/CANONICAL_LAYER_IDENTITY_CONTRACT.md, STORAGE_PRESERVATION_CONTRACT.md, PHYSICAL_STORAGE_ARCHITECTURE.md (all CLOSED/FROZEN v1.0.0); CLAUDE.md invariant RECOMPUTE != RECOVER)
  - Identity Check is the ONLY legal load path; hash comparison uses caller-supplied Class A snapshot bytes, never HEAD declarations.
  - A missing cost_model_id / fill_model_id / walk_kernel is UNIDENTIFIED, never a default.
  - Store is append-only; the writer will not emit a Class B record without the Class A snapshot the Identity Check requires; the reader returns PRESERVED records only.
  - Identity hash algorithms are frozen in the identity contract, not imported from HEAD schema.
  - Query joins are field equality of copied primary keys after Identity Check; no recompute of L1/L2 from L0, no folding occupancy from events, no import of feature_pipeline / encoder / crt_engine.
  - certify.py is SHADOW XAUUSD certification only: write-time producers may run there, query-time uses IdentityQuery only; not production, grants no G001.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): IdentityStore._load_bindings_index -> _progress [i] -> _ts_iso [i] -> _quiet_producers [i] -> feature_order_hash [i] -> engine_close_basis [i] -> _state_name [i] -> _update_path [i]
- Called from: identity.certify:run_certification, identity.check:_check_l1, identity.store:IdentityStore.__init__, identity.store:IdentityStore.write

CODE (only these functions are under review; STUBS are context only)
### identity.store:IdentityStore._load_bindings_index  (src/identity/store.py:80-88)
   80|     def _load_bindings_index(self) -> None:
   81|         if not self.bindings_path.is_file():
   82|             return
   83|         for line in self.bindings_path.read_text(encoding="utf-8").splitlines():
   84|             if not line.strip():
   85|                 continue
   86|             row = json.loads(line)
   87|             pk = tuple(row.get("pk") or [])
   88|             self._bindings_index[(row.get("layer"), pk)] = dict(row.get("snapshots") or {})

### identity.certify:_quiet_producers  (src/identity/certify.py:71-89)
   71| def _quiet_producers() -> None:
   72|     import logging
   73|     for name in (
   74|         "CRT_ENGINE_V2",
   75|         "CRT.EventLog",
   76|         "CRT.RangeDetector",
   77|         "CRT.StateMachine",
   78|         "CRT.UltronRisk",
   79|         "CRT.Execution",
   80|         "CRT.Reset",
   81|         "CRT.Orchestrator",
   82|         "CRT.ParentFeed",
   83|         "FEATURE_PIPELINE",
   84|         "trade_system",
   85|         "LlamaGate",
   86|     ):
   87|         lg = logging.getLogger(name)
   88|         lg.setLevel(logging.CRITICAL)
   89|         lg.propagate = False

### identity.hashes:feature_order_hash  (src/identity/hashes.py:35-40)
   35| def feature_order_hash(names: Sequence[str]) -> str:
   36|     """SHA-256[:16] of ordered names. Matches identity contract / feature_schema algorithm
   37|     without importing CANONICAL_FEATURES (HEAD substitution is forbidden on load).
   38|     """
   39|     payload = json.dumps(list(names), sort_keys=False).encode()
   40|     return hashlib.sha256(payload).hexdigest()[:16]

### identity.outcome:engine_close_basis  (src/identity/outcome.py:77-83)
   77| def engine_close_basis() -> dict[str, str]:
   78|     """Named tokens for CRTEngine-closed trades. Bound on write, never on load."""
   79|     return {
   80|         "walk_kernel": ENGINE_CLOSE_WALK,
   81|         "cost_model_id": ENGINE_CLOSE_COST,
   82|         "fill_model_id": ENGINE_CLOSE_FILL,
   83|     }

### identity.certify:_state_name  (src/identity/certify.py:44-51)
   44| def _state_name(value: Any) -> str:
   45|     if value is None:
   46|         return ""
   47|     name = getattr(value, "name", None)
   48|     if name:
   49|         return str(name)
   50|     text = str(value).strip()
   51|     return text

### identity.certify:_update_path  (src/identity/certify.py:54-68)
   54| def _update_path(path: dict[str, Any], rec: Mapping[str, Any]) -> None:
   55|     entry = float(path["entry_px"])
   56|     risk = float(path["risk"])
   57|     if risk <= 0:
   58|         return
   59|     high = float(rec["high"])
   60|     low = float(rec["low"])
   61|     if path["direction"] == "long":
   62|         mfe_px = high - entry
   63|         mae_px = entry - low
   64|     else:
   65|         mfe_px = entry - low
   66|         mae_px = high - entry
   67|     path["mfe"] = max(float(path["mfe"]), mfe_px / risk)
   68|     path["mae"] = max(float(path["mae"]), mae_px / risk)
TRIVIAL (omitted, <= 4 lines): _progress, _ts_iso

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


============================== PACKET B-0125 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0125 (tier B) - root identity.query:occupancy_series_key
- Intended behaviour (spec):
  [identity] (authority: src/identity/{check,store,hashes,query,certify}.py module docstrings; docs/governance/CANONICAL_LAYER_IDENTITY_CONTRACT.md, STORAGE_PRESERVATION_CONTRACT.md, PHYSICAL_STORAGE_ARCHITECTURE.md (all CLOSED/FROZEN v1.0.0); CLAUDE.md invariant RECOMPUTE != RECOVER)
  - Identity Check is the ONLY legal load path; hash comparison uses caller-supplied Class A snapshot bytes, never HEAD declarations.
  - A missing cost_model_id / fill_model_id / walk_kernel is UNIDENTIFIED, never a default.
  - Store is append-only; the writer will not emit a Class B record without the Class A snapshot the Identity Check requires; the reader returns PRESERVED records only.
  - Identity hash algorithms are frozen in the identity contract, not imported from HEAD schema.
  - Query joins are field equality of copied primary keys after Identity Check; no recompute of L1/L2 from L0, no folding occupancy from events, no import of feature_pipeline / encoder / crt_engine.
  - certify.py is SHADOW XAUUSD certification only: write-time producers may run there, query-time uses IdentityQuery only; not production, grants no G001.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): occupancy_series_key -> BarReplay.recovered [i] -> IdentityQuery.at_l0 [i] -> l0_key -> IdentityQuery.preserved -> IdentityQuery.outcomes_for_geometry [i] -> l4_key
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### identity.query:occupancy_series_key  (src/identity/query.py:31-36)
   31| def occupancy_series_key(record: Mapping[str, Any]) -> tuple:
   32|     return l0_key(record) + (
   33|         record.get("producer_id"),
   34|         record.get("topology_id"),
   35|         record.get("track_id"),
   36|     )

### identity.query:IdentityQuery.at_l0  (src/identity/query.py:72-88)
   72|     def at_l0(self, l0_record: Mapping[str, Any]) -> BarReplay:
   73|         """Replay one bar. Requires PRESERVED L0. Children join by copied L0 PK only."""
   74|         l0 = self.store.read("L0", l0_record)
   75|         replay = BarReplay(l0=l0)
   76|         if not l0.preserved:
   77|             replay.join = STATUS_UNIDENTIFIED
   78|             return replay
   79|         key = l0_key(l0.record or l0_record)
   80|         replay.l1 = [r for r in self.preserved("L1") if l0_key(r) == key]
   81|         replay.l2 = [r for r in self.preserved("L2") if l0_key(r) == key]
   82|         replay.l3_occupancy = [r for r in self.preserved("L3_OCCUPANCY") if l0_key(r) == key]
   83|         replay.l3_events = [r for r in self.preserved("L3_EVENT") if l0_key(r) == key]
   84|         if replay.l3_events:
   85|             replay.l3_event_series = self.store.read_event_series(replay.l3_events)
   86|         replay.l4 = [r for r in self.preserved("L4") if l0_key(r) == key]
   87|         replay.l5 = [r for r in self.preserved("L5") if l0_key(r) == key]
   88|         return replay

### identity.query:IdentityQuery.preserved  (src/identity/query.py:65-70)
   65|     def preserved(self, layer: str) -> list[dict[str, Any]]:
   66|         out: list[dict[str, Any]] = []
   67|         for r in self.scan_checked(layer):
   68|             if r.status == STATUS_PRESERVED and r.record is not None:
   69|                 out.append(dict(r.record))
   70|         return out

### identity.query:IdentityQuery.outcomes_for_geometry  (src/identity/query.py:90-96)
   90|     def outcomes_for_geometry(self, l4_record: Mapping[str, Any]) -> list[dict[str, Any]]:
   91|         """L5 whose copied L4 PK equals a PRESERVED L4. No trade_id alias."""
   92|         parent = self.store.read("L4", l4_record)
   93|         if not parent.preserved or parent.record is None:
   94|             return []
   95|         want = l4_key(parent.record)
   96|         return [r for r in self.preserved("L5") if l4_key(r) == want]

### identity.query:l4_key  (src/identity/query.py:21-28)
   21| def l4_key(record: Mapping[str, Any]) -> tuple:
   22|     return l0_key(record) + (
   23|         record.get("direction"),
   24|         record.get("entry_px"),
   25|         record.get("sl_px"),
   26|         record.get("geometry_kind"),
   27|         record.get("geometry_schema"),
   28|     )
STUBS (callees outside this flow - signature + first docstring line only)
- identity.store:IdentityStore.read_event_series  src/identity/store.py:200  `def read_event_series(self, events: list[Mapping[str, Any]]) -> CheckResult:`  - Series completeness. Does not fold into occupancy.
- identity.query:IdentityQuery.scan_checked  src/identity/query.py:62  `def scan_checked(self, layer: str) -> list[CheckResult]:`
TRIVIAL (omitted, <= 4 lines): BarReplay.recovered, l0_key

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

