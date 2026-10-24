
============================== PACKET B-0151 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0151 (tier B) - root research.clean_labels.builder:BuildConfig.from_dict
- Intended behaviour (spec):
  [research.clean_labels] (authority: src/research/clean_labels/builder.py module docstring; F-022)
  - Governing path truth is research.measurement.forward_walk(exit_model=intrabar_fixed) and horizon_excursion; stream fields (opportunities.jsonl outcome/rr) are diagnostics only (F-022).
  - Builds TradeNet Bernoulli heads and Envelope continuous targets from the same unit population as the episodes detection projector (geometry extraction mirrors clean_labels.builder._geometry).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): BuildConfig.from_dict -> BuildResult.n_clean [i] -> BuildResult.train_eligible [i] -> write_dataset_artifacts [i]
- Called from: scripts.research.build_clean_labels_tn_env:main
KNOWN (already recorded - do NOT re-report these):
- F-076: 9 SMC primitives (order block, FVG, breaker, mitigation, PDH/PDL, EQH/EQL, CHoCH) are now canonical features — schema 39→48 (v4.0→v5.0), all

CODE (only these functions are under review; STUBS are context only)
### research.clean_labels.builder:BuildConfig.from_dict  (src/research/clean_labels/builder.py:98-114)
   98|     def from_dict(cls, d: dict) -> "BuildConfig":
   99|         from config_layer.strict_config import require_all
  100|         k = require_all(
  101|             d,
  102|             ["instrument", "max_forward", "cost_bps", "max_units",
  103|              "source_path", "candle_path", "builder_entrypoint"],
  104|             section_name="clean_labels", consumer="BuildConfig",
  105|         )
  106|         return cls(
  107|             instrument=str(k["instrument"]),
  108|             max_forward=int(k["max_forward"]),
  109|             cost_bps=float(k["cost_bps"]),
  110|             max_units=None if k["max_units"] is None else int(k["max_units"]),
  111|             source_path=str(k["source_path"]),
  112|             candle_path=str(k["candle_path"]),
  113|             builder_entrypoint=str(k["builder_entrypoint"]),
  114|         )

### research.clean_labels.builder:write_dataset_artifacts  (src/research/clean_labels/builder.py:466-540)
  466| def write_dataset_artifacts(
  467|     result: BuildResult,
  468|     out_dir: Path,
  469|     *,
  470|     write_rows: bool = True,
  471| ) -> dict[str, str]:
  472|     """Write clean JSONL + sidecar metadata + rederive report. Returns path map."""
  473|     out_dir = Path(out_dir)
  474|     out_dir.mkdir(parents=True, exist_ok=True)
  475| 
  476|     dataset_path = out_dir / "clean_labels.jsonl"
  477|     meta_path = out_dir / "dataset_meta.json"
  478|     report_path = out_dir / "label_rederive_report.json"
  479|     freeze_path = out_dir / "freeze.json"
  480| 
  481|     if write_rows:
  482|         with dataset_path.open("w", encoding="utf-8") as fh:
  483|             for row in result.rows:
  484|                 fh.write(json.dumps(row, default=str) + "\n")
  485| 
  486|     freeze = freeze_block()
  487|     freeze_path.write_text(json.dumps(freeze, indent=2), encoding="utf-8")
  488| 
  489|     meta = {
  490|         "created_utc": datetime.now(timezone.utc).isoformat(),
  491|         "protocol_id": PROTOCOL_ID,
  492|         "protocol_hash": result.protocol_hash,
  493|         "schema_hash": result.schema_hash,
  494|         "pit_status": PIT_STATUS,
  495|         "tp2_policy": TP2_POLICY,
  496|         "exit_model": EXIT_MODEL,
  497|         "n_raw": result.n_raw,
  498|         "n_clean": result.n_clean,
  499|         "train_eligible": result.train_eligible,
  500|         "min_samples_train_eligible": MIN_SAMPLES_TRAIN_ELIGIBLE,
  501|         "skips": result.skips,
  502|         "exception_count": len(result.exceptions),
  503|         "exception_samples": result.exceptions[:20],
  504|         "agreement": result.agreement,
  505|         "config": asdict(result.config) if result.config else None,
  506|         "dataset_path": str(dataset_path) if write_rows else None,
  507|         "label_rederive_report_path": str(report_path),
  508|         "authority": "research_dataset_only — no train promote / no neural_fn / no spine",
  509|         "gate_l_checklist": {
  510|             "gate_0_pass": True,
  511|             "prereg_freeze": True,
  512|             "builder_refuses_stream_primary_y": True,
  513|             "versioned_dataset": write_rows,
  514|             "label_def_matches_protocol": True,
  515|             "schema_hash_set": bool(result.schema_hash),
  516|             "pit_status_declared": True,
  517|             "label_rederive_report": True,
  518|             "n_closed_ge_floor": result.train_eligible,
  519|         },
  520|     }
  521|     meta_path.write_text(json.dumps(meta, indent=2, default=str), encoding="utf-8")
  522| 
  523|     report = {
  524|         "protocol_id": PROTOCOL_ID,
  525|         "protocol_hash": result.protocol_hash,
  526|         "agreement": result.agreement,
  527|         "skips": result.skips,
  528|         "n_clean": result.n_clean,
  529|         "n_raw": result.n_raw,
  530|         "forbidden_as_primary": freeze["forbidden_primary_y"],
  531|         "stream_y_used_as_primary": False,
  532|     }
  533|     report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
  534| 
  535|     return {
  536|         "dataset": str(dataset_path) if write_rows else "",
  537|         "meta": str(meta_path),
  538|         "rederive_report": str(report_path),
  539|         "freeze": str(freeze_path),
  540|     }
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.strict_config:require_all  src/config_layer/strict_config.py:109  `def require_all(`  - Return ``{key: section[key]}`` for every key; raise once listing ALL absent keys.
- research.clean_labels.protocol:freeze_block  src/research/clean_labels/protocol.py:43  `def freeze_block() -> dict[str, Any]:`  - Machine-readable freeze payload (hashed into protocol_hash).
TRIVIAL (omitted, <= 4 lines): BuildResult.n_clean, BuildResult.train_eligible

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


============================== PACKET B-0152 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0152 (tier B) - root research.clean_labels.builder:build_dataset
- Intended behaviour (spec):
  [research.clean_labels] (authority: src/research/clean_labels/builder.py module docstring; F-022)
  - Governing path truth is research.measurement.forward_walk(exit_model=intrabar_fixed) and horizon_excursion; stream fields (opportunities.jsonl outcome/rr) are diagnostics only (F-022).
  - Builds TradeNet Bernoulli heads and Envelope continuous targets from the same unit population as the episodes detection projector (geometry extraction mirrors clean_labels.builder._geometry).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): build_dataset -> compute_protocol_hash -> freeze_block -> label_one_unit -> _geometry -> _finite -> _norm_ts -> _feature_vector
- Called from: research.clean_labels.builder:_stream_diag, research.clean_labels.builder:write_dataset_artifacts, scripts.research.build_clean_labels_tn_env:main
KNOWN (already recorded - do NOT re-report these):
- F-076: 9 SMC primitives (order block, FVG, breaker, mitigation, PDH/PDL, EQH/EQL, CHoCH) are now canonical features — schema 39→48 (v4.0→v5.0), all

CODE (only these functions are under review; STUBS are context only)
### research.clean_labels.builder:build_dataset  (src/research/clean_labels/builder.py:386-430)
  386| def build_dataset(
  387|     records: Iterable[dict],
  388|     candles: Sequence,
  389|     ts_to_idx: dict[str, int],
  390|     cfg: BuildConfig,
  391| ) -> BuildResult:
  392|     """Build clean-label rows. Never uses stream outcome/mfe as primary y."""
  393|     protocol_hash = compute_protocol_hash(
  394|         {"instrument": cfg.instrument, "source": cfg.source_path}
  395|     )
  396|     result = BuildResult(
  397|         config=cfg,
  398|         protocol_hash=protocol_hash,
  399|         schema_hash=SCHEMA_HASH,
  400|     )
  401|     skips: dict[str, int] = {}
  402|     rows: list[dict] = []
  403| 
  404|     for rec in records:
  405|         result.n_raw += 1
  406|         if cfg.max_units is not None and len(rows) >= cfg.max_units:
  407|             break
  408|         # skip non-opportunity lines
  409|         if "entry" not in rec or "timestamp" not in rec:
  410|             skips["not_opportunity"] = skips.get("not_opportunity", 0) + 1
  411|             continue
  412|         if rec.get("instrument") and str(rec["instrument"]) != cfg.instrument:
  413|             skips["wrong_instrument"] = skips.get("wrong_instrument", 0) + 1
  414|             continue
  415| 
  416|         row, reason = label_one_unit(rec, candles, ts_to_idx, cfg)
  417|         if reason is not None:
  418|             key = reason.split(":")[0]
  419|             skips[key] = skips.get(key, 0) + 1
  420|             if reason.startswith("walk_") or reason.startswith("horizon_"):
  421|                 result.exceptions.append(reason)
  422|             continue
  423|         assert row is not None
  424|         row["provenance"]["protocol_hash"] = protocol_hash
  425|         rows.append(row)
  426| 
  427|     result.rows = rows
  428|     result.skips = skips
  429|     result.agreement = _compute_agreement(rows)
  430|     return result

### research.clean_labels.protocol:compute_protocol_hash  (src/research/clean_labels/protocol.py:84-90)
   84| def compute_protocol_hash(extra: dict[str, Any] | None = None) -> str:
   85|     """Stable SHA-256 over freeze_block (+ optional instrument scope)."""
   86|     payload = freeze_block()
   87|     if extra:
   88|         payload = {**payload, "extra": extra}
   89|     blob = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
   90|     return hashlib.sha256(blob).hexdigest()

### research.clean_labels.protocol:freeze_block  (src/research/clean_labels/protocol.py:43-81)
   43| def freeze_block() -> dict[str, Any]:
   44|     """Machine-readable freeze payload (hashed into protocol_hash)."""
   45|     return {
   46|         "protocol_id": PROTOCOL_ID,
   47|         "supersedes": PROTOCOL_ID_SUPERSEDED,
   48|         "tp2_policy": TP2_POLICY,
   49|         "tp2_atr_mult": TP2_ATR_MULT,
   50|         "exit_model": EXIT_MODEL,
   51|         "max_forward": MAX_FORWARD,
   52|         "cost_bps": COST_BPS,
   53|         "min_samples_train_eligible": MIN_SAMPLES_TRAIN_ELIGIBLE,
   54|         "pit_status": PIT_STATUS,
   55|         "feature_dim": FEATURE_DIM,
   56|         "timeframe": TIMEFRAME,
   57|         "composite_weights": list(COMPOSITE_WEIGHTS),
   58|         "label_defs": {
   59|             "y_tp1": "forward_walk(intrabar_fixed) with unit TP geometry → TP_HIT",
   60|             "y_tp2": "forward_walk(intrabar_fixed) with TP=+3R (STRETCH_3R_BEFORE_SL) → TP_HIT",
   61|             "y_survives_be": "primary walk Outcome.reached_1r (path MFE >= 1R before/at exit)",
   62|             "y_R_net": "primary walk rr_achieved - cost_r (diagnostic)",
   63|             "y_mfe_r": "horizon_excursion mfe_r (exit-agnostic)",
   64|             "y_mae_r_heat": "abs(horizon_excursion mae_r)",
   65|             "y_holding_bars": "primary walk duration_candles",
   66|             "y_time_to_mfe": "bars until primary-path MFE first attained (within max_forward)",
   67|             "y_time_to_1r": "horizon_excursion bars_to_first_1r",
   68|             "y_expired_timeout": "1 if primary walk outcome == TIMEOUT",
   69|             "tp1_reward_mult": "diagnostic: |tp1-entry|/risk (expected ≈2.0 on BNBUSDT stream)",
   70|         },
   71|         "forbidden_primary_y": [
   72|             "stream.outcome",
   73|             "stream.rr_achieved",
   74|             "stream.mfe as sole survives_be",
   75|         ],
   76|         "tp2_repair": {
   77|             "reason": "L1 SURROGATE_2R identical to unit TP (always 2R on BNB opportunities)",
   78|             "evidence": "docs/governance/tp2_label_repair_report.md",
   79|         },
   80|         "authority": "research_dataset_only",
   81|     }

### research.clean_labels.builder:label_one_unit  (src/research/clean_labels/builder.py:228-383)
  228| def label_one_unit(
  229|     rec: dict,
  230|     candles: Sequence,
  231|     ts_to_idx: dict[str, int],
  232|     cfg: BuildConfig,
  233| ) -> tuple[dict | None, str | None]:
  234|     """Label one opportunity unit. Returns (row, skip_reason).
  235| 
  236|     Primary y fields are path-derived only. Stream fields land under diagnostics.
  237|     """
  238|     geom = _geometry(rec)
  239|     if geom is None:
  240|         return None, "bad_geometry"
  241|     entry, sl, tp1, direction = geom
  242|     risk = abs(entry - sl)
  243|     ts = _norm_ts(rec["timestamp"])
  244|     idx = ts_to_idx.get(ts)
  245|     if idx is None:
  246|         return None, "no_candle_ts"
  247| 
  248|     feats = rec.get("features")
  249|     vec = _feature_vector(feats if isinstance(feats, dict) else {})
  250|     if vec is None:
  251|         return None, "bad_features"
  252| 
  253|     future = list(candles[idx + 1 : idx + 1 + cfg.max_forward])
  254|     if not future:
  255|         return None, "no_future_bars"
  256| 
  257|     # ── primary walk (unit SL + unit TP1) ──────────────────────────────────
  258|     tp1_mult = abs(tp1 - entry) / risk
  259|     if tp1_mult <= 0:
  260|         return None, "non_positive_tp1_mult"
  261|     sig_tp1 = Signal(
  262|         instrument=cfg.instrument,
  263|         timestamp=getattr(candles[idx], "timestamp", None),
  264|         entry_index=idx,
  265|         direction=direction,
  266|         entry=entry,
  267|         sl_atr_mult=1.0,
  268|         tp_atr_mult=tp1_mult,
  269|         atr=risk,
  270|     )
  271|     try:
  272|         oc1 = forward_walk(
  273|             sig_tp1, future, max_forward=cfg.max_forward, exit_model=EXIT_MODEL
  274|         )
  275|     except Exception as exc:  # noqa: BLE001 — skip + catalogue
  276|         return None, f"walk_tp1_error:{type(exc).__name__}"
  277| 
  278|     # ── TP2 stretch walk (L2: TP = +3R; L1 2R collapsed onto unit TP) ────
  279|     sig_tp2 = Signal(
  280|         instrument=cfg.instrument,
  281|         timestamp=getattr(candles[idx], "timestamp", None),
  282|         entry_index=idx,
  283|         direction=direction,
  284|         entry=entry,
  285|         sl_atr_mult=1.0,
  286|         tp_atr_mult=float(TP2_ATR_MULT),
  287|         atr=risk,
  288|     )
  289|     try:
  290|         oc2 = forward_walk(
  291|             sig_tp2, future, max_forward=cfg.max_forward, exit_model=EXIT_MODEL
  292|         )
  293|     except Exception as exc:  # noqa: BLE001
  294|         return None, f"walk_tp2_error:{type(exc).__name__}"
  295| 
  296|     # ── exit-agnostic envelope ────────────────────────────────────────────
  297|     sig_env = Signal(
  298|         instrument=cfg.instrument,
  299|         timestamp=getattr(candles[idx], "timestamp", None),
  300|         entry_index=idx,
  301|         direction=direction,
  302|         entry=entry,
  303|         sl_atr_mult=1.0,
  304|         tp_atr_mult=1.0,
  305|         atr=risk,
  306|     )
  307|     try:
  308|         hexc = horizon_excursion(sig_env, future, max_forward=cfg.max_forward)
  309|     except Exception as exc:  # noqa: BLE001
  310|         return None, f"horizon_error:{type(exc).__name__}"
  311| 
  312|     y_tp1 = 1.0 if oc1.outcome == "TP_HIT" else 0.0
  313|     y_tp2 = 1.0 if oc2.outcome == "TP_HIT" else 0.0
  314|     y_survives_be = 1.0 if oc1.reached_1r else 0.0
  315| 
  316|     cost_frac = cfg.cost_bps / 10_000.0
  317|     cost_r = (cost_frac * entry / risk) if risk > 0 else 0.0
  318|     y_r_net = float(oc1.rr_achieved) - cost_r
  319| 
  320|     mfe_r_path = float(oc1.mfe) / risk if risk > 0 else 0.0
  321|     mae_r_heat_path = abs(float(oc1.mae)) / risk if risk > 0 else 0.0
  322|     ttm = _bars_to_mfe(direction, entry, future, float(oc1.mfe))
  323| 
  324|     diag = _stream_diag(rec, risk)
  325| 
  326|     row = {
  327|         "unit_id": _unit_id(cfg.instrument, ts, direction, entry, sl),
  328|         "instrument": cfg.instrument,
  329|         "decision_ts": ts,
  330|         "entry_index": idx,
  331|         "side": direction,
  332|         "entry": entry,
  333|         "sl": sl,
  334|         "tp1": tp1,
  335|         "tp2": None,  # not in source geometry — stretch level is policy-only
  336|         "tp2_policy": TP2_POLICY,
  337|         "tp2_stretch_r": float(TP2_ATR_MULT),
  338|         "tp1_reward_mult": round(tp1_mult, 8),
  339|         "risk_distance": risk,
  340|         "features": {name: vec[i] for i, name in enumerate(LEGACY_FEATURE_NAMES)},
  341|         "feature_vector": vec,
  342|         # ── TradeNet clean heads (PRIMARY y) ──
  343|         "y_tp1": y_tp1,
  344|         "y_tp2": y_tp2,
  345|         "y_survives_be": y_survives_be,
  346|         "y_R_net": round(y_r_net, 6),
  347|         # ── Envelope continuous (PRIMARY y) ──
  348|         "y_mfe_r": hexc["mfe_r"],
  349|         "y_mae_r_heat": abs(hexc["mae_r"]) if hexc["mae_r"] is not None else None,
  350|         "y_holding_bars": int(oc1.duration_candles),
  351|         "y_time_to_mfe": ttm,
  352|         "y_time_to_1r": hexc.get("bars_to_first_1r"),
  353|         "y_expired_timeout": 1.0 if oc1.outcome == "TIMEOUT" else 0.0,
  354|         "y_reached_0_5r": bool(hexc.get("reached_0_5r")),
  355|         "y_reached_1r_horizon": bool(hexc.get("reached_1r")),
  356|         "y_reached_2r_horizon": bool(hexc.get("reached_2r")),
  357|         # path (walk-bounded) excursions — diagnostic for envelope vs walk
  358|         "path_mfe_r": round(mfe_r_path, 6),
  359|         "path_mae_r_heat": round(mae_r_heat_path, 6),
  360|         "path_outcome": oc1.outcome,
  361|         "path_time_to_tp": oc1.time_to_tp,
  362|         "path_time_to_failure": oc1.time_to_failure,
  363|         # stream diagnostics only
  364|         "diagnostics": diag,
  365|         "provenance": {
  366|             "protocol_id": PROTOCOL_ID,
  367|             "protocol_hash": "",  # filled by build_dataset
  368|             "schema_hash": SCHEMA_HASH,
  369|             "pit_status": PIT_STATUS,
  370|             "exit_model": EXIT_MODEL,
  371|             "cost_bps": cfg.cost_bps,
  372|             "max_forward": cfg.max_forward,
  373|             "tp2_policy": TP2_POLICY,
  374|             "feature_dim": FEATURE_DIM,
  375|             "composite_weights": list(COMPOSITE_WEIGHTS),
  376|             "builder_entrypoint": cfg.builder_entrypoint,
  377|             "source_path": cfg.source_path,
  378|             "candle_path": cfg.candle_path,
  379|             "label_authority": "forward_walk+horizon_excursion",
  380|             "stream_y_primary": False,
  381|         },
  382|     }
  383|     return row, None

### research.clean_labels.builder:_geometry  (src/research/clean_labels/builder.py:176-197)
  176| def _geometry(rec: dict) -> tuple[float, float, float, str] | None:
  177|     """Return (entry, sl, tp1, direction) or None."""
  178|     if not all(k in rec for k in ("entry", "sl", "direction", "timestamp")):
  179|         return None
  180|     if not _finite(rec["entry"]) or not _finite(rec["sl"]):
  181|         return None
  182|     entry = float(rec["entry"])
  183|     sl = float(rec["sl"])
  184|     if abs(entry - sl) <= 0:
  185|         return None
  186|     direction = str(rec["direction"]).lower()
  187|     if direction not in ("long", "short"):
  188|         return None
  189|     if "tp" in rec:
  190|         tp_raw = rec["tp"]
  191|     elif "tp1" in rec:
  192|         tp_raw = rec["tp1"]
  193|     else:
  194|         return None
  195|     if not _finite(tp_raw):
  196|         return None
  197|     return entry, sl, float(tp_raw), direction

### research.clean_labels.builder:_feature_vector  (src/research/clean_labels/builder.py:153-173)
  153| def _feature_vector(feats: dict) -> list[float] | None:
  154|     if not isinstance(feats, dict):
  155|         return None
  156|     try:
  157|         vec = extract_feature_vector(feats)
  158|     except (ValueError, KeyError, TypeError, AssertionError):
  159|         # fallback: ordered floats if all canonical keys present
  160|         try:
  161|             missing = [k for k in CANONICAL_FEATURES if k not in feats]
  162|             if missing:
  163|                 return None
  164|             vec = [float(feats[k]) for k in CANONICAL_FEATURES]
  165|         except (TypeError, ValueError):
  166|             return None
  167|     if len(vec) == CANONICAL_FEATURE_DIM:
  168|         vec = [v for i, v in enumerate(vec) if i != MACD_HIST_RAW_IDX]
  169|     if len(vec) != LEGACY_FEATURE_DIM:
  170|         return None
  171|     if not all(math.isfinite(float(v)) for v in vec):
  172|         return None
  173|     return [float(v) for v in vec]
STUBS (callees outside this flow - signature + first docstring line only)
- research.clean_labels.builder:_compute_agreement  src/research/clean_labels/builder.py:433  `def _compute_agreement(rows: list[dict]) -> dict[str, Any]:`
- research.measurement.forward_walk:forward_walk  src/research/measurement/forward_walk.py:80  `def forward_walk(`  - Forward-walk `future` bars; return a measured Outcome.
- research.measurement.forward_walk:horizon_excursion  src/research/measurement/forward_walk.py:362  `def horizon_excursion(signal: Signal, future: Sequence, *, max_forward: int = 40) -> dict:`  - [forensics Layer-2] EXIT-AGNOSTIC max favorable/adverse excursion over the horizon.
- research.clean_labels.builder:_bars_to_mfe  src/research/clean_labels/builder.py:217  `def _bars_to_mfe(direction: str, entry: float, future: Sequence, mfe_price: float) -> int | None:`
- research.clean_labels.builder:_stream_diag  src/research/clean_labels/builder.py:200  `def _stream_diag(rec: dict, risk: float) -> dict[str, Any]:`
- research.clean_labels.builder:_unit_id  src/research/clean_labels/builder.py:148  `def _unit_id(instrument: str, ts: str, direction: str, entry: float, sl: float) -> str:`
- features.dataset_builder:extract_feature_vector  src/features/dataset_builder.py:38  `def extract_feature_vector(features: dict) -> list:`  - Extract and order features into a canonical float vector for BitNet input.
TRIVIAL (omitted, <= 4 lines): _finite, _norm_ts

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.sha256[2], research.contracts.Signal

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


============================== PACKET B-0153 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0153 (tier B) - root research.cli:cmd_run
- Intended behaviour (spec):
  [research.cli] (authority: src/research/cli.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - cli.py — thin entrypoint for the research harness.
  - python -m research.cli run --hypothesis ALL --config configs/research/research_config.json
  - Business logic lives in HypothesisRunner; this only wires argparse → runner → disk.
  [research.goal_alignment] (authority: src/research/goal_alignment.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - goal_alignment.py ================================================================================ Research-loop G001 alignment (target-strategy-architecture.md §13 item6 / §14.D "Expectancy/PF/DD/trades-per-month vs G001 reported every candidate").
  - Generalizes the ad-hoc mapping already proven in `scripts/research/run_h_g001_001_sweep_veto.py` (`_metrics_dict` / `_goal_metrics_for_validator`) into a reusable module so every research driver can report the same gap-to-G001 the backtest side already does via `config_layer.goal_validator.GoalValidator` / `BacktestMetrics.distribution["goal_report"]`.
  - Unit-honesty (matches the established precedent, not a new convention): - `trades_per_month` requires an explicit observation window — EdgeReport carries a trade COUNT, not a corpus duration, so callers that know the corpus span (via `corpus_span_months`) pass it in; otherwise this criterion SKIPs rather than guessing a duration. - `avg_rr` has no faithful EdgeReport field; `expectancy_rr` (net mean R) is used as the same documented proxy the sweep-veto driver uses. - `max_drawdown_pct` is intentionally OMITTED: EdgeReport's `max_drawdown_rr` is a sequence-of-trades R-multiple drawdown, not an
  - This module is measure-only — it never gates a research run and never writes production config (§4 research/isolation invariant).
  [research.provenance] (authority: src/research/provenance.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - provenance.py — versioned realism/method stamps for research artifacts.
  - Every `edge_report.json` carries these so a stored verdict is permanently interpretable: the assumed execution reality, the cost model, and (at M4) the qualification method. The research↔spine realism difference is therefore self-documenting and greppable — it can never drift unnoticed. Bump a version whenever the thing it names changes.
  - target-strategy-architecture.md §14.D also asks for "config hash, feature schema hash" on every experiment record — `production_config_block()` below closes that: it stamps which PRODUCTION config (ACTIVE_VERSION + its hash) and which canonical feature schema were live when the research ran, so a finding can be tied back to the spine truth it was measured against. This is DISTINCT from `cfg.sha256()` (the research config's own hash, stamped separately at each call site) — one says "which research recipe", this says "which spine truth". `strategy_id` is deliberately NOT stamped here: no researc
  [research.runner] (authority: src/research/runner.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - runner.py — HypothesisRunner: stream CSVs → detect → forward_walk → EdgeReport.
  - The M3 deliverable. Its single most important property is **determinism**: the same candles + the same config + the same hypothesis source ⇒ byte-identical `edge_report`. That matters more than profit factor — reproducible evidence is the foundation the qualification gate (M4) and the ledger (M5) stand on.
  - Determinism is achieved by: * loading candles deterministically via the existing `CandleLoader`, * iterating instruments in sorted order, * controls/hypotheses being pure + seeded, * the serialized `edge_report` carrying NO wall-clock (run_id / timestamp / git live only in the separate `run_manifest`), * numeric fields pre-rounded in `EdgeAggregator`.
  - Provenance: `config_sha256` and `hypothesis_sha256` ARE deterministic, so they live in `edge_report` itself — making M5 ledger integrity trivial.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): cmd_run -> _which_hypotheses -> edge_report_json -> run_result_to_dict -> git_commit -> corpus_span_months -> goal_report_for_edge -> edge_report_metrics_dict
- Called from: research.goal_alignment:attach_goal_reports, research.provenance:write_report, scripts.research.m5_mtf_information:main, scripts.research.model_shadow_protocol:main, scripts.research.phase_b_conditional_entropy:main
KNOWN (already recorded - do NOT re-report these):
- F-039: The L3 dataset-integrity pre-flight is `backtest_v2`-only; every other CandleLoader path relies solely on the inline L1/L2 backstop

CODE (only these functions are under review; STUBS are context only)
### research.cli:cmd_run  (src/research/cli.py:65-139)
   65| def cmd_run(args: argparse.Namespace) -> int:
   66|     # The spine hypothesis' ProductionSpineSource reads its prod_version from the SAME config
   67|     # file the run uses; pin it so `--config` is authoritative (no-op for non-spine hypotheses).
   68|     import os
   69|     os.environ["RESEARCH_SPINE_CONFIG"] = str(args.config)
   70|     cfg = ResearchConfig.from_file(args.config)
   71|     csv_map = _build_csv_map(cfg)
   72|     if not csv_map:
   73|         print(f"No CSVs matched {cfg.pattern} in {cfg.data_dir}")
   74|         return 1
   75| 
   76|     runner = HypothesisRunner(cfg)
   77|     out_root = Path(args.out)
   78|     run_id = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
   79| 
   80|     for name in _which_hypotheses(args.hypothesis, args.controls):
   81|         rr = runner.run(name, csv_map)
   82|         out_dir = out_root / name / run_id
   83|         out_dir.mkdir(parents=True, exist_ok=True)
   84| 
   85|         # Deterministic artifact (no wall-clock) — safe to byte-compare across runs.
   86|         (out_dir / "edge_report.json").write_text(edge_report_json(rr), encoding="utf-8")
   87|         # Wall-clock / environment provenance lives separately.
   88|         manifest = {
   89|             "run_id": run_id,
   90|             "generated_at": datetime.now(timezone.utc).isoformat(),
   91|             "git_commit": _git_commit(),
   92|             "hypothesis": name,
   93|             "config_path": str(args.config),
   94|             "config_sha256": rr.config_sha256,
   95|             "hypothesis_sha256": rr.hypothesis_sha256,
   96|             "instruments": sorted(csv_map),
   97|         }
   98|         # Corpus identity proof: which exact admitted bytes a windowed run actually read.
   99|         # Empty for a config with no `window` declared — the plain CandleLoader path
  100|         # carries no such object today (see HypothesisRunner.corpus_provenance's docstring).
  101|         if runner.corpus_provenance:
  102|             manifest["corpus_provenance"] = runner.corpus_provenance
  103|         (out_dir / "run_manifest.json").write_text(
  104|             json.dumps(manifest, sort_keys=True, indent=2), encoding="utf-8")
  105| 
  106|         # §13 item6 / §14.D — measure-only G001 gap report, written SEPARATELY from
  107|         # edge_report.json (which must stay wall-clock-free / byte-comparable across
  108|         # runs, matching run_manifest.json's precedent for anything with a duration
  109|         # or timestamp dependency). Best-effort per instrument: a corpus whose
  110|         # timestamp column can't be parsed just SKIPs trades_per_month for that
  111|         # instrument rather than failing the whole run.
  112|         try:
  113|             from research.goal_alignment import corpus_span_months, goal_report_for_edge
  114|             months_by_instrument = {}
  115|             for instr, csv_path in csv_map.items():
  116|                 try:
  117|                     months_by_instrument[instr] = corpus_span_months(csv_path)
  118|                 except Exception:
  119|                     months_by_instrument[instr] = None
  120|             pooled_months = next(iter(m for m in months_by_instrument.values() if m), None)
  121|             goal_doc = {
  122|                 "pooled": goal_report_for_edge(rr.pooled, pooled_months),
  123|                 "per_instrument": {
  124|                     instr: goal_report_for_edge(edge, months_by_instrument.get(instr))
  125|                     for instr, edge in sorted(rr.per_instrument.items())
  126|                 },
  127|             }
  128|             (out_dir / "goal_report.json").write_text(
  129|                 json.dumps(goal_doc, sort_keys=True, indent=2), encoding="utf-8")
  130|         except Exception as _goal_exc:  # noqa: BLE001
  131|             logging.getLogger("research.cli").warning(
  132|                 "goal_report.json generation failed (non-blocking): %s", _goal_exc
  133|             )
  134| 
  135|         p = rr.pooled
  136|         print(f"[{name:20s}] pooled n={p.n:6d} WR={p.win_rate:.3f} "
  137|               f"PF(net)={p.profit_factor:7.3f} E(net)={p.expectancy_rr:+.4f} "
  138|               f"-> {out_dir / 'edge_report.json'}")
  139|     return 0

### research.cli:_which_hypotheses  (src/research/cli.py:54-62)
   54| def _which_hypotheses(arg: str, include_controls: bool) -> list[str]:
   55|     if arg != "ALL":
   56|         return [arg]
   57|     names = []
   58|     for name, hyp in sorted(HYPOTHESIS_REGISTRY.items()):
   59|         if hyp.family == "control" and not include_controls:
   60|             continue
   61|         names.append(name)
   62|     return names

### research.runner:run_result_to_dict  (src/research/runner.py:268-289)
  268| def run_result_to_dict(rr: RunResult) -> dict:
  269|     """The deterministic artifact — NO wall-clock; safe to byte-compare across runs."""
  270|     d = {
  271|         "hypothesis": rr.hypothesis,
  272|         "config_sha256": rr.config_sha256,
  273|         "hypothesis_sha256": rr.hypothesis_sha256,
  274|         "pooled": dataclasses.asdict(rr.pooled),
  275|         "per_instrument": {k: dataclasses.asdict(v) for k, v in sorted(rr.per_instrument.items())},
  276|     }
  277|     # Versioned realism/cost provenance — deterministic (no wall-clock), so the artifact
  278|     # stays byte-comparable across runs while self-documenting the truth standard.
  279|     # `cost_model=rr.cost_model_provenance` is None for the flat model (byte-identical to
  280|     # every report before component costs existed — `truth_standard_block` treats an omitted
  281|     # `cost_model` kwarg and an explicit `None` identically) and the full SEM-015 component
  282|     # breakdown otherwise.
  283|     # tie_break=TIE_BREAK_PRODUCTION: this runner measures via forward_walk/
  284|     # forward_walk_oco, both hardcoding the SL-first convention (CH-measurement-
  285|     # basis-declaration).
  286|     d.update(provenance_block(rr.exit_model, rr.round_trip_bps,
  287|                               tie_break=TIE_BREAK_PRODUCTION,
  288|                               cost_model=rr.cost_model_provenance))
  289|     return d

### research.provenance:git_commit  (src/research/provenance.py:162-168)
  162| def git_commit() -> str:
  163|     """HEAD commit of the git repo containing the process cwd, or ``"unknown"`` on any failure."""
  164|     try:
  165|         return subprocess.check_output(["git", "rev-parse", "HEAD"],
  166|                                        stderr=subprocess.DEVNULL).decode().strip()
  167|     except Exception:
  168|         return "unknown"

### research.goal_alignment:corpus_span_months  (src/research/goal_alignment.py:39-57)
   39| def corpus_span_months(csv_path: str) -> float:
   40|     """Wall-clock span of an OHLCV CSV's timestamp column, in months (~30.437
   41|     days). Floors at one bar's worth of months so a degenerate 0/1-row corpus
   42|     never divides trades_per_month by zero."""
   43|     from data_ingestion.corpus_store import load as _corpus_load  # CH-corpus-ssot: the corpus SSOT
   44|     df = _corpus_load(csv_path, sequence_check=False).frame()
   45|     ts_col = next((c for c in df.columns if str(c).strip().lower() in
   46|                    ("timestamp", "datetime", "date time", "open time")), None)
   47|     if ts_col is None:
   48|         raise ValueError(
   49|             f"corpus_span_months: no timestamp-like column in {csv_path} "
   50|             f"(columns={list(df.columns)})"
   51|         )
   52|     ts = pd.to_datetime(df[ts_col], errors="coerce")
   53|     if len(ts) < 2 or ts.isna().all():
   54|         return 1.0
   55|     delta = ts.iloc[-1] - ts.iloc[0]
   56|     days = max(delta.total_seconds() / 86400.0, 1.0)
   57|     return max(days / 30.437, 1.0 / 30.437)

### research.goal_alignment:goal_report_for_edge  (src/research/goal_alignment.py:80-89)
   80| def goal_report_for_edge(
   81|     report: EdgeReport,
   82|     months_observed: Optional[float] = None,
   83|     spec: Optional[GoalSpec] = None,
   84| ) -> dict:
   85|     """The G001 gap block for one EdgeReport — same shape as the backtest side's
   86|     `BacktestMetrics.distribution["goal_report"]`. Measure-only; never gates."""
   87|     metrics = edge_report_metrics_dict(report, months_observed)
   88|     gr: GoalReport = GoalValidator.evaluate(metrics, spec=spec or load_goal_spec())
   89|     return gr.to_dict()

### research.goal_alignment:edge_report_metrics_dict  (src/research/goal_alignment.py:60-77)
   60| def edge_report_metrics_dict(report: EdgeReport, months_observed: Optional[float] = None) -> dict:
   61|     """Map an EdgeReport onto the metric-name vocabulary GoalValidator.evaluate()
   62|     understands. `months_observed=None` omits trades_per_month (SKIP, not a guess)."""
   63|     metrics: dict[str, Any] = {
   64|         "win_rate":     float(report.win_rate),
   65|         "expectancy_r": float(report.expectancy_rr),
   66|         # Documented proxy (matches run_h_g001_001_sweep_veto.py precedent): no
   67|         # faithful "average RR achieved" field exists on EdgeReport, so net mean
   68|         # R (expectancy_rr) stands in for avg_rr. NOT a distinct measurement.
   69|         "avg_rr":       float(report.expectancy_rr),
   70|         # max_drawdown_pct intentionally omitted: max_drawdown_rr is a sequence-of-
   71|         # trades R-multiple drawdown, not a portfolio-equity percentage — the units
   72|         # are not comparable without a risk-per-trade assumption this module
   73|         # refuses to invent silently.
   74|     }
   75|     if months_observed is not None and months_observed > 0:
   76|         metrics["trades_per_month"] = round(report.n / months_observed, 4)
   77|     return metrics
STUBS (callees outside this flow - signature + first docstring line only)
- research.cli:_build_csv_map  src/research/cli.py:39  `def _build_csv_map(cfg: ResearchConfig) -> dict[str, str]:`
- research.runner:HypothesisRunner.__init__  src/research/runner.py:132  `def __init__(self, config: ResearchConfig):`
- research.provenance:provenance_block  src/research/provenance.py:232  `def provenance_block(`  - Realism + cost-model + production-truth provenance (M4 adds qual/method versions).
- data_ingestion.corpus_store:load  src/data_ingestion/corpus_store.py:707  `def load(`  - Return THE authoritative corpus for `path` (see the block comment above).
- config_layer.goal_schema:load_goal_spec  src/config_layer/goal_schema.py:139  `def load_goal_spec(version: Optional[str] = None) -> GoalSpec:`  - Load the active `goal` spec. FAIL-SOFT: a missing section returns a
TRIVIAL (omitted, <= 4 lines): edge_report_json

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.evaluate[10], ?.frame[2], ?.from_file[3]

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


============================== PACKET B-0154 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0154 (tier B) - root research.cli:cmd_qualify
- Intended behaviour (spec):
  [research.costs] (authority: src/research/costs.py module docstring; F-025, F-035, F-082)
  - Flat conservative round-trip haircut for the falsification phase: entry 0.05% + exit 0.05% + slippage reserve 0.02% = 0.12% = 12 bps, applied symmetrically to every trade.
  - A model that slightly OVER-penalizes is preferred to one that under-estimates (it must not manufacture false edges).
  - forward_walk stays pure GROSS geometry; cost is converted to R units (cost_price / risk_distance) and subtracted so every gate qualifies on NET RR.
  - Measured per-instrument component costs (SEM-015 ComponentCostModel) are an additive, default-off alternative; the flat model must stay byte-identical when that is not selected (F-082).
  [research.cli] (authority: src/research/cli.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - cli.py — thin entrypoint for the research harness.
  - python -m research.cli run --hypothesis ALL --config configs/research/research_config.json
  - Business logic lives in HypothesisRunner; this only wires argparse → runner → disk.
  [research.qualification] (authority: src/research/qualification.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - qualification.py — M4 QualificationGate for the Edge Discovery Program.
  - The rejection gate. A hypothesis is PROMOTE only if it clears **seven ordered gates**:
  - 1. sample size — n >= min_samples (else INSUFFICIENT) 2. expectancy (NET) — E[R] >= expectancy_min 3. profit factor (NET) — PF >= pf_min 4. beats control — E[R] > the WINNING control's E[R] (baseline_delta > 0) 5. OOS retention — IS & OOS both E[R] > 0 AND oos/is >= oos_retention_min 6. permutation sig. — one-sided two-sample permutation p (vs winning control) <= alpha 7. Benjamini-Hochberg — survives FDR correction across all hypotheses in the cohort
  - Gates 1–6 are per-hypothesis and short-circuit (the first failure is `reject_reasons[0]`, i.e. the nearest failure gate). Gate 7 is a cohort-level multiple-comparison correction — **the single most important defense against a broad search becoming a false-discovery engine.** Everything is NET of costs (EdgeAggregator already nets).
  - ISOLATION: pure stdlib + research-internal imports only — never the live spine. DETERMINISM: the permutation RNG is seeded from the hypothesis name, so verdicts are byte-reproducible.
  [research.runner] (authority: src/research/runner.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - runner.py — HypothesisRunner: stream CSVs → detect → forward_walk → EdgeReport.
  - The M3 deliverable. Its single most important property is **determinism**: the same candles + the same config + the same hypothesis source ⇒ byte-identical `edge_report`. That matters more than profit factor — reproducible evidence is the foundation the qualification gate (M4) and the ledger (M5) stand on.
  - Determinism is achieved by: * loading candles deterministically via the existing `CandleLoader`, * iterating instruments in sorted order, * controls/hypotheses being pure + seeded, * the serialized `edge_report` carrying NO wall-clock (run_id / timestamp / git live only in the separate `run_manifest`), * numeric fields pre-rounded in `EdgeAggregator`.
  - Provenance: `config_sha256` and `hypothesis_sha256` ARE deterministic, so they live in `edge_report` itself — making M5 ledger integrity trivial.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): cmd_qualify -> _build_csv_map -> HypothesisRunner.__init__ -> _bind_cost_model -> ComponentCostModel.from_manifest [i] -> _net_rrs -> evaluate_pre_bh -> _split_is_oos
- Called from: research.cli:cmd_run, research.oracle.labeler:main, research.probes.costs_path:load_cost_model, research.qualify_matrix:winning_control, research.regime_conditioning:_expectancy
KNOWN (already recorded - do NOT re-report these):
- F-039: The L3 dataset-integrity pre-flight is `backtest_v2`-only; every other CandleLoader path relies solely on the inline L1/L2 backstop
- F-042: The weekly liquidity-sweep ontology (ICT/CRT Mon+Tue accumulation -> Wed-Fri sweep -> reversal) does NOT clear the M4 gate on FX majors — Pr
- F-054: Bottom-up feature-DAG certification: L0→L2 frontier PROMOTED with mechanical transitive invalidation; B2A conditionality resolved; B2B STOPP
- F-082: The XAUUSD research cost model was ~11x too punitive AND its stop fills were free — two opposite instrument defects, both now measured again

CODE (only these functions are under review; STUBS are context only)
### research.cli:cmd_qualify  (src/research/cli.py:142-225)
  142| def cmd_qualify(args: argparse.Namespace) -> int:
  143|     import os
  144|     os.environ["RESEARCH_SPINE_CONFIG"] = str(args.config)   # see cmd_run note
  145|     cfg = ResearchConfig.from_file(args.config)
  146|     csv_map = _build_csv_map(cfg)
  147|     if not csv_map:
  148|         print(f"No CSVs matched {cfg.pattern} in {cfg.data_dir}")
  149|         return 1
  150| 
  151|     runner = HypothesisRunner(cfg)
  152|     # Reuse the SAME binding `runner` just made (not a second, independently-hardcoded
  153|     # `CostModel(cfg.round_trip_bps)`) — that second construction used to always be flat
  154|     # bps regardless of `cfg.cost_model`, so the actual M4 verdict (this function) silently
  155|     # ignored a component-measured cost model even when `HypothesisRunner` was correctly
  156|     # bound to one. Two cost-model instances measuring the same config must never disagree.
  157|     cost = runner.cost_model
  158|     cost_provenance = runner.cost_model_provenance
  159|     agg = EdgeAggregator()
  160|     qcfg = QualConfig.from_research_config(cfg)
  161| 
  162|     # Controls form the falsification baseline. The WINNING control (highest pooled
  163|     # NET expectancy) is the benchmark every hypothesis must beat (gate 4) + the
  164|     # permutation null (gate 6).
  165|     control_names = sorted(n for n, h in HYPOTHESIS_REGISTRY.items() if h.family == "control")
  166|     win_name, win_rrs, win_exp = "none", [], float("-inf")
  167|     for name in control_names:
  168|         per = runner.collect(name, csv_map)
  169|         rrs = []
  170|         for outs in per.values():
  171|             rrs.extend(_net_rrs(outs, cost))
  172|         rep = agg.aggregate(name, sorted(csv_map), [o for outs in per.values() for o in outs],
  173|                             cost_model=cost)
  174|         if rep.expectancy_rr > win_exp:
  175|             win_name, win_rrs, win_exp = name, rrs, rep.expectancy_rr
  176|     if win_exp == float("-inf"):
  177|         win_name, win_rrs, win_exp = "none", [], 0.0
  178| 
  179|     # Candidate hypotheses (non-controls). Gates 1–6 per hypothesis, then cohort BH.
  180|     hyp_names = [n for n, h in sorted(HYPOTHESIS_REGISTRY.items()) if h.family != "control"]
  181|     states = {}
  182|     for name in hyp_names:
  183|         per = runner.collect(name, csv_map)
  184|         report = agg.aggregate(name, sorted(csv_map),
  185|                                [o for outs in per.values() for o in outs], cost_model=cost)
  186|         states[name] = evaluate_pre_bh(report, per, win_name, win_rrs, win_exp, qcfg, cost)
  187| 
  188|     bh_inputs = {n: st.p_value for n, st in states.items() if st.passed_1_to_6}
  189|     bh_survivors = benjamini_hochberg(bh_inputs, qcfg.significance_alpha)
  190| 
  191|     finals = {n: finalize(st, bh_survivors, qcfg) for n, st in states.items()}
  192| 
  193|     report_doc = {
  194|         "qualification_version": QUALIFICATION_VERSION,
  195|         "permutation_method_version": PERMUTATION_METHOD_VERSION,
  196|         "permutation_count": qcfg.n_permutations,   # method vs count, separated
  197|         "bh_method_version": BH_METHOD_VERSION,
  198|         # `cfg.round_trip_bps` stays positional even for a component model -- per
  199|         # `truth_standard_block`'s own doc, it is retained as "what WOULD have been
  200|         # charged" for side-by-side comparison; `cost_model=` is what actually overrides
  201|         # `slippage_model` to the real component id when one is bound.
  202|         # tie_break=TIE_BREAK_PRODUCTION: this qualification measures via forward_walk,
  203|         # which hardcodes the SL-first convention in both exit models (CH-measurement-
  204|         # basis-declaration) — declaring what actually ran, not a guess.
  205|         **provenance_block(cfg.exit_model, cfg.round_trip_bps,
  206|                            tie_break=TIE_BREAK_PRODUCTION, cost_model=cost_provenance),
  207|         "config_sha256": cfg.sha256(),
  208|         "winning_control": win_name,
  209|         "alpha": qcfg.significance_alpha,
  210|         "hypotheses": {n: dataclasses.asdict(finals[n]) for n in sorted(finals)},
  211|     }
  212|     out_dir = Path(args.out)
  213|     out_dir.mkdir(parents=True, exist_ok=True)
  214|     (out_dir / "qualification_report.json").write_text(
  215|         json.dumps(report_doc, sort_keys=True, indent=2), encoding="utf-8")
  216| 
  217|     print(f"winning_control={win_name} (E[R]={win_exp:+.4f})  alpha={qcfg.significance_alpha}")
  218|     for n in sorted(finals):
  219|         r = finals[n]
  220|         nearest = r.reject_reasons[0] if r.reject_reasons else ""
  221|         print(f"  [{r.verdict:11s}] {n:20s} n={r.n:6d} PF={r.profit_factor:7.3f} "
  222|               f"E={r.expectancy_rr:+.4f} p={r.p_value:.4f} {nearest}")
  223|     promoted = [n for n in finals if finals[n].verdict == "PROMOTE"]
  224|     print(f"\nPROMOTE: {promoted or 'none'}  -> {out_dir / 'qualification_report.json'}")
  225|     return 0

### research.cli:_build_csv_map  (src/research/cli.py:39-48)
   39| def _build_csv_map(cfg: ResearchConfig) -> dict[str, str]:
   40|     data_dir = Path(cfg.data_dir)
   41|     paths = sorted(data_dir.glob(cfg.pattern))
   42|     csv_map: dict[str, str] = {}
   43|     for p in paths:
   44|         instrument = p.stem.split("_")[0]               # BTCUSDT_M15 -> BTCUSDT
   45|         csv_map[instrument] = str(p)
   46|     if isinstance(cfg.instruments, list):
   47|         csv_map = {k: v for k, v in csv_map.items() if k in set(cfg.instruments)}
   48|     return csv_map

### research.runner:HypothesisRunner.__init__  (src/research/runner.py:132-142)
  132|     def __init__(self, config: ResearchConfig):
  133|         self.config = config
  134|         self.cost_model, self.cost_model_provenance = _bind_cost_model(config)
  135|         self.agg = EdgeAggregator()
  136|         # Populated per-instrument by `_load_candles` ONLY on the windowed corpus_store path
  137|         # -- {instrument: {dataset_id, csv_sha256, csv_path, requested, resolved}} -- so a run
  138|         # manifest can prove which exact admitted bytes a window read, per the same discipline
  139|         # `corpus_gate.CorpusAdmission` states for the non-windowed path. Empty for a run with
  140|         # no `config.window` declared (the plain CandleLoader path carries no such object to
  141|         # surface today; adding that is a separate, larger change, out of this scope).
  142|         self.corpus_provenance: "dict[str, dict]" = {}

### research.runner:_bind_cost_model  (src/research/runner.py:69-107)
   69| def _bind_cost_model(config: ResearchConfig):
   70|     """Resolve the cost model `config.cost_model` declares.
   71| 
   72|     "flat_bps" -> today's `CostModel(config.round_trip_bps)`, byte-identical to every run
   73|     before this function existed. "component_measured" -> a `ComponentCostModel` built from
   74|     `config.cost_model_manifest_path`, with the manifest's OWN sha256 recomputed and recorded
   75|     at bind time — never trusted from the declared path alone (mirrors
   76|     `visual_crt/measure.py:_bind_cost_model`'s "a provenance string nobody recomputes is a
   77|     comment, not evidence"). Fails closed via `ComponentCostModel.from_manifest`'s own
   78|     MEASURED-status gate — an unmeasured/partial manifest raises, it never silently degrades
   79|     to the flat haircut.
   80| 
   81|     Returns `(cost_model, provenance_dict_or_None)`.
   82|     """
   83|     if config.cost_model == "flat_bps":
   84|         return CostModel(config.round_trip_bps), None
   85|     if config.cost_model != "component_measured":
   86|         raise ValueError(f"_bind_cost_model: unrecognised cost_model {config.cost_model!r}")
   87| 
   88|     manifest_path = Path(config.cost_model_manifest_path)
   89|     manifest_bytes = manifest_path.read_bytes()
   90|     manifest_sha256 = hashlib.sha256(manifest_bytes).hexdigest()
   91|     manifest = json.loads(manifest_bytes.decode("utf-8"))
   92| 
   93|     instruments = config.instruments
   94|     if not (isinstance(instruments, list) and len(instruments) == 1):
   95|         raise ValueError(
   96|             "_bind_cost_model: cost_model='component_measured' requires universe.instruments "
   97|             f"to be a single-element list (got {instruments!r}) — a component calibration is "
   98|             "instrument-specific; binding one manifest to an ambiguous multi-instrument or "
   99|             "'ALL' universe would silently misprice every instrument it doesn't match."
  100|         )
  101|     instrument = instruments[0]
  102| 
  103|     model = ComponentCostModel.from_manifest(
  104|         manifest, instrument=instrument,
  105|         source=f"{manifest_path.as_posix()} sha256:{manifest_sha256}",
  106|     )
  107|     return model, model.provenance()

### research.costs:ComponentCostModel.from_manifest  (src/research/costs.py:152-217)
  152|     def from_manifest(cls, manifest: dict, *, instrument: str, source: str) -> "ComponentCostModel":
  153|         """Build from an `mt5_cost_calibration` manifest dict.
  154| 
  155|         FAIL-CLOSED on the components this model charges. Spread, commission and
  156|         STOP slippage must each carry status MEASURED; a partial manifest raises
  157|         rather than letting a component become a silent 0.0.
  158| 
  159|         ENTRY slippage is handled explicitly rather than defaulted. Market-order
  160|         slippage is frequently absent from a calibration (the reference XAUUSD run
  161|         has n=0 MARKET fills, status INSUFFICIENT_DATA). When it is missing this
  162|         falls back to the measured STOP slippage as a declared **conservative
  163|         proxy** — conservative because a stop triggers into momentum and so
  164|         typically slips at least as much as a market order — and records
  165|         `entry_slippage_basis=PROXY_FROM_STOP` so the assumption travels with the
  166|         number into every report. It never falls back to zero.
  167|         """
  168|         statuses = manifest.get("statuses") or {}
  169|         required = ("spread", "commission", "slippage_stop")
  170|         missing = [k for k in required if statuses.get(k) not in _USABLE_STATUS]
  171|         if missing:
  172|             raise UnmeasuredCostError(
  173|                 f"ComponentCostModel.from_manifest({instrument}): components {missing} are not "
  174|                 f"{MEASURED} (got {[statuses.get(k) for k in missing]}). Refusing to default them "
  175|                 "to 0.0 — measure them, or keep the instrument on the flat-bps model."
  176|             )
  177|         block = manifest.get("c_per_side") or {}
  178|         if block.get("status") not in _USABLE_STATUS:
  179|             raise UnmeasuredCostError(
  180|                 f"ComponentCostModel.from_manifest({instrument}): c_per_side.status="
  181|                 f"{block.get('status')!r}, expected {MEASURED}"
  182|             )
  183|         comp = block.get("components") or {}
  184|         stop_slip = float(comp["stop_slippage_usd"])
  185| 
  186|         entry_slip_raw = comp.get("entry_slippage_usd")
  187|         if entry_slip_raw is not None and statuses.get("slippage_market") in _USABLE_STATUS:
  188|             entry_slip, basis = float(entry_slip_raw), ENTRY_SLIP_MEASURED
  189|         else:
  190|             entry_slip, basis = stop_slip, ENTRY_SLIP_PROXY_FROM_STOP
  191| 
  192|         # Swap lives in a sidecar file, not inline in the manifest. Read it when the
  193|         # manifest points at one; otherwise leave it None (= UNMEASURED). It is NOT
  194|         # defaulted to 0.0 — a silent zero here would make overnight carry free.
  195|         swap: dict = manifest.get("swap") or {}
  196|         if not swap:
  197|             swap_path = (manifest.get("outputs") or {}).get("swap_json")
  198|             if swap_path and Path(swap_path).is_file():
  199|                 loaded = json.loads(Path(swap_path).read_text(encoding="utf-8"))
  200|                 if loaded.get("status") in _USABLE_STATUS:
  201|                     swap = loaded
  202|         return cls(
  203|             half_spread=float(comp["half_spread_usd"]),
  204|             commission=abs(float(comp["commission_per_oz_usd"])),
  205|             entry_slippage=entry_slip,
  206|             stop_slippage=stop_slip,
  207|             swap_long_per_night=(
  208|                 float(swap["swap_long_usd_per_oz"]) if "swap_long_usd_per_oz" in swap else None
  209|             ),
  210|             swap_short_per_night=(
  211|                 float(swap["swap_short_usd_per_oz"]) if "swap_short_usd_per_oz" in swap else None
  212|             ),
  213|             instrument=instrument,
  214|             source=source,
  215|             status=MEASURED,
  216|             entry_slippage_basis=basis,
  217|         )

### research.qualification:_net_rrs  (src/research/qualification.py:69-85)
   69| def _net_rrs(outcomes: list[Outcome], cost: CostModel) -> list[float]:
   70|     """Net every outcome's gross R by `cost`. `exit_kind`/`direction` are passed only to a
   71|     cost model that accepts them (SEM-015 `ComponentCostModel`, exit-aware: charges stop
   72|     slippage on a stop exit and NOT on a take-profit) — mirrors
   73|     `EdgeAggregator.aggregate`'s exact duck-typing (`metrics.py`). Calling a component
   74|     model's `net_rr` positionally (its old form here) would silently default EVERY outcome
   75|     to `exit_kind="SL_HIT"` pricing regardless of the outcome's real exit — a real mispricing
   76|     bug for the permutation test (gate 6) specifically, since gates 1-5 already route through
   77|     `EdgeAggregator.aggregate`, which was already fixed."""
   78|     _exit_aware = "exit_kind" in inspect.signature(cost.net_rr).parameters
   79|     return [
   80|         cost.net_rr(
   81|             o.rr_achieved, o.signal.entry, o.signal.sl_atr_mult * o.signal.atr,
   82|             **({"exit_kind": o.outcome, "direction": o.signal.direction} if _exit_aware else {}),
   83|         )
   84|         for o in outcomes
   85|     ]

### research.qualification:evaluate_pre_bh  (src/research/qualification.py:182-238)
  182| def evaluate_pre_bh(
  183|     report: EdgeReport,
  184|     per_instrument: dict[str, list[Outcome]],
  185|     winning_control_name: str,
  186|     winning_control_rrs: list[float],
  187|     winning_control_exp: float,
  188|     qcfg: QualConfig,
  189|     cost: CostModel,
  190| ) -> _GateState:
  191|     """Run gates 1–6 for one hypothesis (short-circuit on first failure)."""
  192|     agg = EdgeAggregator()
  193|     is_outs, oos_outs = _split_is_oos(per_instrument, qcfg.oos_split)
  194|     is_report = agg.aggregate(report.hypothesis, report.instruments, is_outs, cost_model=cost)
  195|     oos_report = agg.aggregate(report.hypothesis, report.instruments, oos_outs, cost_model=cost)
  196|     oos_retention = (oos_report.expectancy_rr / is_report.expectancy_rr
  197|                      if is_report.expectancy_rr > 0 else 0.0)
  198|     baseline_delta = report.expectancy_rr - winning_control_exp
  199| 
  200|     rr = []
  201|     for outs in per_instrument.values():
  202|         rr.extend(_net_rrs(outs, cost))
  203|     p_value = permutation_p_value(rr, winning_control_rrs, qcfg.n_permutations,
  204|                                   _seed_for(report.hypothesis))
  205| 
  206|     reasons: list[str] = []
  207|     insufficient = False
  208| 
  209|     def fail(gate: str, msg: str):
  210|         reasons.append(f"FAILED_{gate}: {msg}")
  211| 
  212|     # 1 sample
  213|     if report.n < qcfg.min_samples:
  214|         fail("gate1_sample", f"n={report.n} < min_samples={qcfg.min_samples}")
  215|         insufficient = True
  216|     # 2 expectancy
  217|     elif report.expectancy_rr < qcfg.expectancy_min:
  218|         fail("gate2_expectancy", f"E[R]={report.expectancy_rr} < {qcfg.expectancy_min}")
  219|     # 3 profit factor
  220|     elif report.profit_factor < qcfg.pf_min:
  221|         fail("gate3_profit_factor", f"PF={report.profit_factor} < {qcfg.pf_min}")
  222|     # 4 beats winning control
  223|     elif baseline_delta <= 0:
  224|         fail("gate4_beats_control",
  225|              f"E[R]={report.expectancy_rr} <= {winning_control_name} E[R]={winning_control_exp}")
  226|     # 5 OOS retention
  227|     elif not (is_report.expectancy_rr > 0 and oos_report.expectancy_rr > 0
  228|               and oos_retention >= qcfg.oos_retention_min):
  229|         fail("gate5_oos_retention",
  230|              f"is_E={is_report.expectancy_rr} oos_E={oos_report.expectancy_rr} "
  231|              f"retention={round(oos_retention, 4)} < {qcfg.oos_retention_min}")
  232|     # 6 permutation significance
  233|     elif p_value > qcfg.significance_alpha:
  234|         fail("gate6_permutation", f"p={round(p_value, 4)} > alpha={qcfg.significance_alpha}")
  235| 
  236|     passed_1_to_6 = not reasons
  237|     return _GateState(report, is_report, oos_report, winning_control_name, baseline_delta,
  238|                       oos_retention, p_value, reasons, passed_1_to_6, insufficient)

### research.qualification:_split_is_oos  (src/research/qualification.py:92-104)
   92| def _split_is_oos(
   93|     per_instrument: dict[str, list[Outcome]], oos_split: float
   94| ) -> tuple[list[Outcome], list[Outcome]]:
   95|     """Chronological per-instrument split (outcomes are already in detection order):
   96|     first (1-oos_split) → IS, last oos_split → OOS, then pooled across instruments."""
   97|     is_outs: list[Outcome] = []
   98|     oos_outs: list[Outcome] = []
   99|     for instrument in sorted(per_instrument):
  100|         outs = per_instrument[instrument]
  101|         cut = int(round(len(outs) * (1.0 - oos_split)))
  102|         is_outs.extend(outs[:cut])
  103|         oos_outs.extend(outs[cut:])
  104|     return is_outs, oos_outs
STUBS (callees outside this flow - signature + first docstring line only)
- research.qualification:benjamini_hochberg  src/research/qualification.py:144  `def benjamini_hochberg(pvalues: dict[str, float], alpha: float) -> set[str]:`  - Return the set of names whose p-values survive BH FDR control at `alpha`.
- research.qualification:finalize  src/research/qualification.py:241  `def finalize(state: _GateState, bh_survivors: set[str], qcfg: QualConfig) -> EdgeReport:`  - Apply gate 7 (cohort BH) and produce the verdict-filled EdgeReport.
- research.provenance:provenance_block  src/research/provenance.py:232  `def provenance_block(`  - Realism + cost-model + production-truth provenance (M4 adds qual/method versions).
- research.qualification:QualConfig.from_research_config  src/research/qualification.py:56  `def from_research_config(cls, rc) -> "QualConfig":`
- research.runner:HypothesisRunner.collect  src/research/runner.py:233  `def collect(self, hypothesis: str, csv_map: dict[str, str]) -> dict[str, list[Outcome]]:`  - Per-instrument ordered Outcomes (chronological within each instrument).
- research.qualification:permutation_p_value  src/research/qualification.py:107  `def permutation_p_value(`  - One-sided two-sample permutation test: P(perm mean-diff >= observed) under the
- research.qualification:_seed_for  src/research/qualification.py:157  `def _seed_for(name: str) -> int:`

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.aggregate[2], ?.from_file[3], ?.net_rr[3], ?.provenance[2], ?.sha256[2], cls, research.costs.CostModel, research.measurement.metrics.EdgeAggregator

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


============================== PACKET B-0155 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0155 (tier B) - root research.cli:main
- Intended behaviour (spec):
  [research.cli] (authority: src/research/cli.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - cli.py — thin entrypoint for the research harness.
  - python -m research.cli run --hypothesis ALL --config configs/research/research_config.json
  - Business logic lives in HypothesisRunner; this only wires argparse → runner → disk.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### research.cli:main  (src/research/cli.py:228-248)
  228| def main(argv: list[str] | None = None) -> int:
  229|     parser = argparse.ArgumentParser(prog="research", description="Edge Discovery research harness")
  230|     sub = parser.add_subparsers(dest="command", required=True)
  231| 
  232|     run_p = sub.add_parser("run", help="run a hypothesis (or ALL) across the universe")
  233|     run_p.add_argument("--hypothesis", default="ALL",
  234|                        help="hypothesis name or ALL (default: ALL registered)")
  235|     run_p.add_argument("--config", default=str(DEFAULT_CONFIG_PATH))
  236|     run_p.add_argument("--out", default="results/research")
  237|     run_p.add_argument("--controls", action="store_true",
  238|                        help="include falsification controls when --hypothesis ALL")
  239|     run_p.set_defaults(func=cmd_run)
  240| 
  241|     q_p = sub.add_parser("qualify", help="M4: run the 7-gate QualificationGate over all hypotheses")
  242|     q_p.add_argument("--config", default=str(DEFAULT_CONFIG_PATH))
  243|     q_p.add_argument("--out", default="results/research/qualification")
  244|     q_p.set_defaults(func=cmd_qualify)
  245| 
  246|     args = parser.parse_args(argv)
  247|     logging.basicConfig(level=logging.WARNING, format="%(message)s")
  248|     return args.func(args)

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


============================== PACKET B-0156 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0156 (tier B) - root research.conditional_entropy_grid:bar_features
- Intended behaviour (spec):
  [research.conditional_entropy_grid] (authority: src/research/conditional_entropy_grid.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - conditional_entropy_grid.py — Phase B (B1): where, if anywhere, does next-direction become conditionally predictable?
  - MEASURE-ONLY, fully spine-free (candle-only proxies — no CRT/sweep/telemetry labels; that is B2). Generalises `process_diagnostics.direction_conditional_entropy` (vol-band only) to a configurable partition `session x vol-tercile x momentum-regime`, measured at multiple horizons, across instruments.
  - The inferential object is the PARTITION, not the cell (the key statistical discipline): * per cell we report H(sign r_{t+h} | cell), n, p_up -> EXPLANATORY (interpretation) * per (instrument, horizon) PARTITION we test the information gain IG = H(sign r_{t+h}) - H(sign r_{t+h} | partition) against a label-permutation null (shuffle the direction labels, preserving cell cardinalities), so adding cells cannot trivially "win" -> INFERENTIAL (p-value) The caller (driver) BH-corrects the partition p-values within each family (per-instrument vs pooled) and only then interprets cells inside significan
  - Pure & deterministic: numpy + stdlib, seeded permutations, no wall-clock, no spine import. Reuses the audited entropy primitive `process_diagnostics._conditional_entropy_bits`, the research ATR, and the same tercile cuts as `process_characterization`.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): bar_features -> vol_terciles -> hour_to_session -> hour_of -> vol_label -> momentum_label
- Called from: scripts.research.phase_b_conditional_entropy:main, scripts.research.phase_e_structural_asymmetry:main

CODE (only these functions are under review; STUBS are context only)
### research.conditional_entropy_grid:bar_features  (src/research/conditional_entropy_grid.py:86-111)
   86| def bar_features(
   87|     candles: Sequence,
   88|     *,
   89|     session_windows: dict,
   90|     atr_period: int,
   91|     mom_lookback: int,
   92|     mom_eps: float,
   93| ) -> BarFeatures:
   94|     bars = list(candles)
   95|     n = len(bars)
   96|     closes = np.asarray([float(b.close) for b in bars], dtype=float)
   97|     atrs = np.zeros(n, dtype=float)
   98|     for i in range(1, n):
   99|         atrs[i] = _atr(bars[max(0, i - atr_period): i + 1], atr_period)
  100| 
  101|     lo, hi = vol_terciles(atrs)
  102|     valid_from = max(atr_period, mom_lookback)
  103|     cells: list[str] = [""] * n
  104|     for i in range(n):
  105|         if i < valid_from or atrs[i] <= 0.0:
  106|             continue
  107|         session = hour_to_session(hour_of(bars[i].timestamp), session_windows)
  108|         vol = vol_label(atrs[i], lo, hi)
  109|         mom = momentum_label((closes[i] - closes[i - mom_lookback]) / atrs[i], mom_eps)
  110|         cells[i] = f"{session}|{vol}|{mom}"
  111|     return BarFeatures(closes=closes, atrs=atrs, cells=cells, valid_from=valid_from)

### research.conditional_entropy_grid:vol_terciles  (src/research/conditional_entropy_grid.py:59-65)
   59| def vol_terciles(atr_vals: np.ndarray) -> tuple[float, float]:
   60|     """Data-driven 33.3/66.7 ATR percentiles (same cuts as process_characterization)."""
   61|     a = np.asarray(atr_vals, dtype=float)
   62|     a = a[a > 0.0]
   63|     if a.size == 0:
   64|         return float("nan"), float("nan")
   65|     return float(np.percentile(a, 100.0 / 3.0)), float(np.percentile(a, 200.0 / 3.0))

### research.conditional_entropy_grid:hour_to_session  (src/research/conditional_entropy_grid.py:50-56)
   50| def hour_to_session(hour: int, windows: dict) -> str:
   51|     """Map an hour to a session label via half-open [start, end) integer-hour windows.
   52|     `windows` = {name: [start, end]} covering 0..23 exactly once; falls back to 'OFF'."""
   53|     for name, (start, end) in windows.items():
   54|         if start <= hour < end:
   55|             return name
   56|     return "OFF"

### research.conditional_entropy_grid:hour_of  (src/research/conditional_entropy_grid.py:37-47)
   37| def hour_of(ts) -> int:
   38|     """UTC hour from a Candle timestamp (datetime or ISO string)."""
   39|     if isinstance(ts, datetime):
   40|         return ts.hour
   41|     s = str(ts)
   42|     # "YYYY-MM-DD HH:MM:SS" / ISO "…THH:…"
   43|     sep = "T" if "T" in s else " "
   44|     try:
   45|         return int(s.split(sep)[1][:2])
   46|     except (IndexError, ValueError):
   47|         return 0
STUBS (callees outside this flow - signature + first docstring line only)
- research.indicators:atr  src/research/indicators.py:12  `def atr(window: Sequence, period: int = 14) -> float:`  - Average True Range over the last `period` bars of `window`.
TRIVIAL (omitted, <= 4 lines): vol_label, momentum_label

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

