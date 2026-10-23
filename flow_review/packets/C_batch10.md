
============================== PACKET C-0186 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0186 (tier C) - root training.phase5_calibration:Phase5Config.from_prod_config
- Intended behaviour (spec):
  [training] (authority: docs/topics/training-calibration.md; CLAUDE.md 1, 4, 6.5; F-001)
  - Training is OFFLINE: mine paired records -> fit -> Phase-5 calibration gate -> register -> promote only if it beats the active model by the GOV-3 margin (PROMOTION_MARGIN 2%). No automated live re-training loop exists.
  - Phase-5 hard gate: corr >= 0.10, calibration error <= 0.25, CV-stable, >= 30 validation samples; a rejected calibration raises (no silent registration).
  - Dataset/label quality: stream `outcome`/rr_achieved labels are F-022-contaminated; clean labels come from forward_walk(intrabar_fixed).
  [training.phase5_calibration] (authority: src/training/phase5_calibration.py module docstring; training-calibration.md)
  - Post-training quality gate before registration, parameterised by the phase5_calibration config section; hard defaults apply when the section is absent (fail-open on missing config, fail-fast on gate failures).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): Phase5Config.from_prod_config -> _require
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-060: The live Gaussian channel is an UNPARAMETERIZED kernel that degenerates to a near-CONSTANT — the deferred FM-031 scale defect, consumed

CODE (only these functions are under review; STUBS are context only)
### training.phase5_calibration:Phase5Config.from_prod_config  (src/training/phase5_calibration.py:75-84)
   75|     def from_prod_config(cls) -> "Phase5Config":
   76|         return cls(
   77|             val_ratio        = float(_require("val_ratio",        0.30)),
   78|             min_val_samples  = int(  _require("min_val_samples",  30)),
   79|             min_corr         = float(_require("min_corr",         0.10)),
   80|             max_cal_error    = float(_require("max_cal_error",    0.25)),
   81|             cv_corr_std_max  = float(_require("cv_corr_std_max",  0.05)),
   82|             cv_n_folds       = int(  _require("cv_n_folds",       3)),
   83|             require_cv_stable= bool( _require("require_cv_stable", True)),
   84|         )

### training.phase5_calibration:_require  (src/training/phase5_calibration.py:49-55)
   49| def _require(key: str, default):
   50|     """Return config value or hard default; logs when falling back."""
   51|     val = _P5_CFG.get(key)
   52|     if val is None:
   53|         log.debug("phase5_calibration: '%s' not in config, default=%s", key, default)
   54|         return default
   55|     return val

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


============================== PACKET C-0188 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0188 (tier C) - root training.stage1_dataset_builder:main
- Intended behaviour (spec):
  [training] (authority: docs/topics/training-calibration.md; CLAUDE.md 1, 4, 6.5; F-001)
  - Training is OFFLINE: mine paired records -> fit -> Phase-5 calibration gate -> register -> promote only if it beats the active model by the GOV-3 margin (PROMOTION_MARGIN 2%). No automated live re-training loop exists.
  - Phase-5 hard gate: corr >= 0.10, calibration error <= 0.25, CV-stable, >= 30 validation samples; a rejected calibration raises (no silent registration).
  - Dataset/label quality: stream `outcome`/rr_achieved labels are F-022-contaminated; clean labels come from forward_walk(intrabar_fixed).
  [training.stage1_dataset_builder] (authority: src/training/stage1_dataset_builder.py module docstring)
  - Reads opportunities.jsonl per (instrument, run_id), enriches with regime / RR-bucket / duration-bucket / win_flag / feature_quality / replay_ready, rejects malformed or low-quality records, and writes a DETERMINISTIC per-scope JSONL dataset plus four integrity reports. Pipeline: discovery -> validation -> transform -> shard write -> external merge -> hash -> reports; memory bound per instrument-run.
  - opportunities.jsonl is a DETECTION STREAM, not a trade ledger (F-022).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): transform_record -> _safe_float -> rr_bucket -> duration_bucket -> regime_for -> compute_feature_quality -> _merge_shards_to_final [i] -> _shard_iter
- Called from: training.stage1_dataset_builder:build_dataset

CODE (only these functions are under review; STUBS are context only)
### training.stage1_dataset_builder:transform_record  (src/training/stage1_dataset_builder.py:461-543)
  461| def transform_record(
  462|     raw: dict,
  463|     normalized: dict,
  464|     source_meta: dict,
  465|     min_feature_quality: float,
  466| ) -> tuple:
  467|     """Enrich a normalized record. Returns (record_or_None, rejection_reason)."""
  468|     features = normalized["features"]
  469|     extras = normalized["extra_features"]
  470| 
  471|     rr_raw = raw.get("rr_achieved", raw.get("pnl_rr_net"))
  472|     try:
  473|         rr = float(rr_raw)
  474|     except (TypeError, ValueError):
  475|         return None, "schema_mismatch"
  476| 
  477|     duration_raw = raw.get("duration_candles", 0)
  478|     try:
  479|         duration = int(duration_raw) if duration_raw is not None else 0
  480|     except (TypeError, ValueError):
  481|         duration = 0
  482| 
  483|     mfe = _safe_float(raw.get("mfe"))
  484|     mae = _safe_float(raw.get("mae"))
  485| 
  486|     win_flag = 1 if rr > 0 else 0
  487|     rr_bid, rr_label = rr_bucket(rr)
  488|     dur_bid, dur_label = duration_bucket(duration)
  489|     regime = regime_for(features)
  490| 
  491|     quality = compute_feature_quality(features)
  492|     if quality["score"] < min_feature_quality:
  493|         return None, "low_feature_quality"
  494| 
  495|     rr_is_finite = (rr == rr and rr != float("inf") and rr != float("-inf"))
  496|     replay_ready = bool(
  497|         quality["score"] >= min_feature_quality
  498|         and rr_is_finite
  499|         and duration >= 0
  500|         and len(features) == len(CANONICAL_FEATURES)
  501|     )
  502| 
  503|     record = {
  504|         "instrument": raw["instrument"],
  505|         "timestamp": raw["timestamp"],
  506|         "direction": raw.get("direction", ""),
  507|         "entry": _safe_float(raw.get("entry")),
  508|         "sl": _safe_float(raw.get("sl")),
  509|         "tp": _safe_float(raw.get("tp")),
  510|         "outcome": raw.get("outcome", "UNKNOWN"),
  511|         "rr_achieved": rr,
  512|         "duration_candles": duration,
  513|         "mfe": mfe,
  514|         "mae": mae,
  515|         "win_flag": win_flag,
  516|         "regime": regime,
  517|         "rr_bucket_id": rr_bid,
  518|         "rr_bucket_label": rr_label,
  519|         "duration_bucket_id": dur_bid,
  520|         "duration_bucket_label": dur_label,
  521|         "features": features,
  522|         "extra_features": extras,
  523|         "metadata": {
  524|             "schema_version": SCHEMA_VERSION,
  525|             "feature_dim": len(CANONICAL_FEATURES),
  526|             "feature_hash": FEATURE_ORDER_HASH,
  527|             "feature_quality": quality["score"],
  528|             "feature_quality_components": {
  529|                 "present_frac": quality["present_frac"],
  530|                 "non_default_frac": quality["non_default_frac"],
  531|                 "finite_frac": quality["finite_frac"],
  532|                 "variance_flag": quality["variance_flag"],
  533|             },
  534|             "extra_feature_count": len(extras),
  535|             "bucket_version": BUCKET_VERSION,
  536|             "replay_ready": replay_ready,
  537|             "replay_version": REPLAY_VERSION,
  538|             "source_run_id": source_meta["run_id"],
  539|             "source_line_no": source_meta["line_no"],
  540|             "source_path": source_meta["path"],
  541|         },
  542|     }
  543|     return record, None

### training.stage1_dataset_builder:rr_bucket  (src/training/stage1_dataset_builder.py:297-308)
  297| def rr_bucket(rr: float) -> tuple:
  298|     """Return (id, label). NaN/inf inputs → (-1, "INVALID")."""
  299|     try:
  300|         v = float(rr)
  301|     except (TypeError, ValueError):
  302|         return -1, "INVALID"
  303|     if v != v:  # NaN
  304|         return -1, "INVALID"
  305|     for low, high, bid, label in RR_BUCKETS:
  306|         if low <= v < high:
  307|             return bid, label
  308|     return -1, "INVALID"

### training.stage1_dataset_builder:duration_bucket  (src/training/stage1_dataset_builder.py:311-322)
  311| def duration_bucket(candles) -> tuple:
  312|     """Return (id, label). Negative / non-numeric → (-1, "INVALID")."""
  313|     try:
  314|         n = int(candles)
  315|     except (TypeError, ValueError):
  316|         return -1, "INVALID"
  317|     if n < 0:
  318|         return -1, "INVALID"
  319|     for low, high, bid, label in DURATION_BUCKETS:
  320|         if low <= n < high:
  321|             return bid, label
  322|     return -1, "INVALID"

### training.stage1_dataset_builder:regime_for  (src/training/stage1_dataset_builder.py:327-344)
  327| def regime_for(features: dict) -> str:
  328|     """Stateless regime classification for dataset labeling.
  329| 
  330|     Matches the priority of ``src/regime/regime_classifier.py`` but without the
  331|     live-trading cooldown — each training record must be labeled independently.
  332|     """
  333|     try:
  334|         atr = float(features.get("atr", 0.5) or 0.0)
  335|         # The runtime classifier reads ``trend_score``; our canonical schema
  336|         # uses ``trend_strength_z`` (signed). Use |trend_strength_z| as proxy.
  337|         trend_score = abs(float(features.get("trend_strength_z", 0.5) or 0.0))
  338|     except (TypeError, ValueError):
  339|         return "RANGING"
  340|     if atr > _ATR_HIGH:
  341|         return "HIGH_VOLATILITY"
  342|     if trend_score > _TREND_HIGH:
  343|         return "TRENDING"
  344|     return "RANGING"

### training.stage1_dataset_builder:compute_feature_quality  (src/training/stage1_dataset_builder.py:349-399)
  349| def compute_feature_quality(features: dict) -> dict:
  350|     """Composite per-record quality score on [0, 1].
  351| 
  352|     Components (each on [0, 1], averaged):
  353|       - present_frac:    fraction of canonical keys present in the dict
  354|       - non_default_frac: fraction of canonical features with non-zero magnitude
  355|       - finite_frac:     fraction of canonical features that are finite numbers
  356|       - variance_flag:   1.0 if the vector has any variance, else 0.0
  357| 
  358|     A vector that is all-zero or all-NaN falls below 0.70 and is rejected.
  359|     """
  360|     n = len(CANONICAL_FEATURES)
  361|     present_count = 0
  362|     finite_count = 0
  363|     nonzero_count = 0
  364|     vals: list = []
  365| 
  366|     for k in CANONICAL_FEATURES:
  367|         if k in features:
  368|             present_count += 1
  369|         raw = features.get(k)
  370|         try:
  371|             f = float(raw) if raw is not None else None
  372|         except (TypeError, ValueError):
  373|             f = None
  374|         if f is None:
  375|             continue
  376|         if f == f and f != float("inf") and f != float("-inf"):
  377|             finite_count += 1
  378|             vals.append(f)
  379|             if abs(f) > 1e-12:
  380|                 nonzero_count += 1
  381| 
  382|     present = present_count / n
  383|     finite = finite_count / n
  384|     non_default = nonzero_count / n
  385|     if len(vals) >= 2:
  386|         mean = sum(vals) / len(vals)
  387|         var = sum((x - mean) ** 2 for x in vals) / len(vals)
  388|         variance_flag = 1.0 if var > 1e-12 else 0.0
  389|     else:
  390|         variance_flag = 0.0
  391| 
  392|     composite = (present + non_default + finite + variance_flag) / 4.0
  393|     return {
  394|         "score": round(composite, 6),
  395|         "present_frac": round(present, 6),
  396|         "non_default_frac": round(non_default, 6),
  397|         "finite_frac": round(finite, 6),
  398|         "variance_flag": variance_flag,
  399|     }

### training.stage1_dataset_builder:_merge_shards_to_final  (src/training/stage1_dataset_builder.py:858-867)
  858| def _merge_shards_to_final(instrument_shards: dict, output_path: Path) -> str:
  859|     """heapq.merge per instrument, alphabetical across instruments."""
  860|     def line_gen():
  861|         for instrument in sorted(instrument_shards.keys()):
  862|             shards = instrument_shards[instrument]
  863|             iterators = [_shard_iter(s) for s in shards]
  864|             for _key, line in heapq.merge(*iterators, key=lambda kv: kv[0]):
  865|                 yield line
  866| 
  867|     return _atomic_write(output_path, line_gen)

### training.stage1_dataset_builder:_shard_iter  (src/training/stage1_dataset_builder.py:870-888)
  870| def _shard_iter(path: Path) -> Iterator:
  871|     """Yield (sort_key, original_line_with_newline) from a shard file."""
  872|     with path.open("r", encoding="utf-8") as fh:
  873|         for line in fh:
  874|             stripped = line.strip()
  875|             if not stripped:
  876|                 continue
  877|             try:
  878|                 rec = json.loads(stripped)
  879|             except json.JSONDecodeError:
  880|                 continue
  881|             md = rec.get("metadata", {})
  882|             key = (
  883|                 rec.get("timestamp", ""),
  884|                 md.get("source_run_id", ""),
  885|                 md.get("source_line_no", 0),
  886|                 rec.get("direction", ""),
  887|             )
  888|             yield key, stripped + "\n"
STUBS (callees outside this flow - signature + first docstring line only)
- training.stage1_dataset_builder:_atomic_write  src/training/stage1_dataset_builder.py:577  `def _atomic_write(path: Path, line_generator) -> str:`  - Stream lines via line_generator() into ``path.tmp``, rename atomically,
TRIVIAL (omitted, <= 4 lines): _safe_float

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


============================== PACKET C-0189 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0189 (tier C) - root training.stage1_dataset_builder:main
- Intended behaviour (spec):
  [training] (authority: docs/topics/training-calibration.md; CLAUDE.md 1, 4, 6.5; F-001)
  - Training is OFFLINE: mine paired records -> fit -> Phase-5 calibration gate -> register -> promote only if it beats the active model by the GOV-3 margin (PROMOTION_MARGIN 2%). No automated live re-training loop exists.
  - Phase-5 hard gate: corr >= 0.10, calibration error <= 0.25, CV-stable, >= 30 validation samples; a rejected calibration raises (no silent registration).
  - Dataset/label quality: stream `outcome`/rr_achieved labels are F-022-contaminated; clean labels come from forward_walk(intrabar_fixed).
  [training.stage1_dataset_builder] (authority: src/training/stage1_dataset_builder.py module docstring)
  - Reads opportunities.jsonl per (instrument, run_id), enriches with regime / RR-bucket / duration-bucket / win_flag / feature_quality / replay_ready, rejects malformed or low-quality records, and writes a DETERMINISTIC per-scope JSONL dataset plus four integrity reports. Pipeline: discovery -> validation -> transform -> shard write -> external merge -> hash -> reports; memory bound per instrument-run.
  - opportunities.jsonl is a DETECTION STREAM, not a trade ledger (F-022).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _atomic_write -> _build_integrity_report [i] -> _write_instrument_summary_csv [i] -> RejectionLedger.add_sample [i] -> BuilderConfig.output_path [i]
- Called from: training.stage1_dataset_builder:_merge_shards_to_final, training.stage1_dataset_builder:build_dataset

CODE (only these functions are under review; STUBS are context only)
### training.stage1_dataset_builder:_atomic_write  (src/training/stage1_dataset_builder.py:577-597)
  577| def _atomic_write(path: Path, line_generator) -> str:
  578|     """Stream lines via line_generator() into ``path.tmp``, rename atomically,
  579|     return the sha256 hex digest of the bytes written.
  580|     """
  581|     path.parent.mkdir(parents=True, exist_ok=True)
  582|     tmp = path.with_suffix(path.suffix + ".tmp")
  583|     sha = hashlib.sha256()
  584|     try:
  585|         with tmp.open("w", encoding="utf-8", newline="\n") as fh:
  586|             for line in line_generator():
  587|                 data = line if line.endswith("\n") else line + "\n"
  588|                 sha.update(data.encode("utf-8"))
  589|                 fh.write(data)
  590|         os.replace(tmp, path)
  591|     finally:
  592|         if tmp.exists():
  593|             try:
  594|                 tmp.unlink()
  595|             except OSError:
  596|                 pass
  597|     return sha.hexdigest()

### training.stage1_dataset_builder:_build_integrity_report  (src/training/stage1_dataset_builder.py:919-965)
  919| def _build_integrity_report(
  920|     cfg: BuilderConfig, manifest: dict, sha: str, output_path_str: str,
  921|     accepted: int, ledger: RejectionLedger,
  922|     rr_b: dict, dur_b: dict, regimes: dict,
  923|     per_inst: dict, duration_sec: float,
  924|     effective_scope: str, replay_ready_count: int,
  925| ) -> dict:
  926|     return {
  927|         "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
  928|         "builder_version": BUILDER_VERSION,
  929|         "bucket_version": BUCKET_VERSION,
  930|         "replay_version": REPLAY_VERSION,
  931|         "schema_version": SCHEMA_VERSION,
  932|         "feature_dim": len(CANONICAL_FEATURES),
  933|         "feature_hash": FEATURE_ORDER_HASH,
  934|         "scope_requested": cfg.market_scope,
  935|         "scope_effective": effective_scope,
  936|         "min_feature_quality": cfg.min_feature_quality,
  937|         "validation_level": cfg.validation_level,
  938|         "strict_layout": cfg.strict_layout,
  939|         "output_path": output_path_str,
  940|         "output_sha256": sha,
  941|         "input_pairs": len(manifest["pairs"]),
  942|         "missing_trades_csv": len(manifest["missing_trades"]),
  943|         "missing_compressed_json": len(manifest["missing_compressed"]),
  944|         "totals": {
  945|             "accepted": accepted,
  946|             "replay_ready": replay_ready_count,
  947|             "rejected_total": ledger.total(),
  948|             "rejected": {
  949|                 "malformed_json": ledger.malformed_json,
  950|                 "missing_features": ledger.missing_features,
  951|                 "schema_mismatch": ledger.schema_mismatch,
  952|                 "type_mismatch": ledger.type_mismatch,
  953|                 "duplicate": ledger.duplicate,
  954|                 "out_of_scope": ledger.out_of_scope,
  955|                 "low_feature_quality": ledger.low_feature_quality,
  956|                 "no_outcome": ledger.no_outcome,
  957|             },
  958|         },
  959|         "per_instrument_accepted": per_inst,
  960|         "rr_bucket_distribution": rr_b,
  961|         "duration_bucket_distribution": dur_b,
  962|         "regime_distribution": regimes,
  963|         "rejection_samples": ledger.samples[:_REJECTION_SAMPLE_CAP],
  964|         "duration_seconds": duration_sec,
  965|     }

### training.stage1_dataset_builder:_write_instrument_summary_csv  (src/training/stage1_dataset_builder.py:891-916)
  891| def _write_instrument_summary_csv(path: Path, stats: dict) -> None:
  892|     path.parent.mkdir(parents=True, exist_ok=True)
  893|     tmp = path.with_suffix(path.suffix + ".tmp")
  894|     headers = [
  895|         "instrument", "n_records", "win_rate", "mean_rr",
  896|         "mean_duration_candles", "mean_feature_quality",
  897|         "replay_ready_count", "regime_dist", "rr_bucket_dist",
  898|     ]
  899|     with tmp.open("w", encoding="utf-8", newline="") as fh:
  900|         writer = csv.writer(fh)
  901|         writer.writerow(headers)
  902|         for instrument in sorted(stats.keys()):
  903|             s = stats[instrument]
  904|             n = max(1, s["n"])
  905|             writer.writerow([
  906|                 instrument,
  907|                 s["n"],
  908|                 round(s["wins"] / n, 6),
  909|                 round(s["sum_rr"] / n, 6),
  910|                 round(s["sum_dur"] / n, 4),
  911|                 round(s["sum_quality"] / n, 6),
  912|                 s["replay_ready"],
  913|                 json.dumps(s["regimes"], sort_keys=True),
  914|                 json.dumps(s["rr_buckets"], sort_keys=True),
  915|             ])
  916|     os.replace(tmp, path)

### training.stage1_dataset_builder:BuilderConfig.output_path  (src/training/stage1_dataset_builder.py:132-137)
  132|     def output_path(self, effective_scope: str | None = None) -> Path:
  133|         scope = (effective_scope or self.market_scope)
  134|         if scope == "auto":
  135|             scope = "crypto"
  136|         name = SCOPE_OUTPUT_NAMES.get(scope, SCOPE_OUTPUT_NAMES["all"])
  137|         return self.output_dir / name
TRIVIAL (omitted, <= 4 lines): RejectionLedger.add_sample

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


============================== PACKET C-0190 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0190 (tier C) - root training.stage1_dataset_builder:main
- Intended behaviour (spec):
  [training] (authority: docs/topics/training-calibration.md; CLAUDE.md 1, 4, 6.5; F-001)
  - Training is OFFLINE: mine paired records -> fit -> Phase-5 calibration gate -> register -> promote only if it beats the active model by the GOV-3 margin (PROMOTION_MARGIN 2%). No automated live re-training loop exists.
  - Phase-5 hard gate: corr >= 0.10, calibration error <= 0.25, CV-stable, >= 30 validation samples; a rejected calibration raises (no silent registration).
  - Dataset/label quality: stream `outcome`/rr_achieved labels are F-022-contaminated; clean labels come from forward_walk(intrabar_fixed).
  [training.stage1_dataset_builder] (authority: src/training/stage1_dataset_builder.py module docstring)
  - Reads opportunities.jsonl per (instrument, run_id), enriches with regime / RR-bucket / duration-bucket / win_flag / feature_quality / replay_ready, rejects malformed or low-quality records, and writes a DETERMINISTIC per-scope JSONL dataset plus four integrity reports. Pipeline: discovery -> validation -> transform -> shard write -> external merge -> hash -> reports; memory bound per instrument-run.
  - opportunities.jsonl is a DETECTION STREAM, not a trade ledger (F-022).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): build_dataset -> resolve_auto_scope -> classify_scope -> _count_records_quick -> iter_opportunities -> is_run_header -> validate_record_shape -> _inc_ledger
- Called from: training.stage1_dataset_builder:main

CODE (only these functions are under review; STUBS are context only)
### training.stage1_dataset_builder:build_dataset  (src/training/stage1_dataset_builder.py:611-848)
  611| def build_dataset(cfg: BuilderConfig) -> BuildResult:
  612|     """Top-level entry point."""
  613|     started = time.time()
  614|     log.info(
  615|         "stage1 build starting | scope=%s level=%s min_quality=%.2f",
  616|         cfg.market_scope, cfg.validation_level, cfg.min_feature_quality,
  617|     )
  618| 
  619|     cfg.output_dir.mkdir(parents=True, exist_ok=True)
  620|     cfg.reports_dir.mkdir(parents=True, exist_ok=True)
  621| 
  622|     # 1. Discovery
  623|     manifest = discover_inputs(cfg)
  624|     manifest_path = cfg.reports_dir / "input_manifest.json"
  625|     _write_json_atomic(manifest_path, manifest)
  626| 
  627|     if not manifest["pairs"]:
  628|         emit_integrity_event(
  629|             "STAGE1_NO_INPUTS", Severity.ERROR, "dataset_builder",
  630|             {"jsonl_root": str(cfg.jsonl_root)},
  631|         )
  632|         if cfg.strict_layout:
  633|             raise RuntimeError(f"No opportunities.jsonl found under {cfg.jsonl_root}")
  634| 
  635|     if cfg.strict_layout and (manifest["missing_trades"] or manifest["missing_compressed"]):
  636|         raise RuntimeError(
  637|             "strict_layout=True; missing companions: "
  638|             f"trades={len(manifest['missing_trades'])} "
  639|             f"compressed={len(manifest['missing_compressed'])}"
  640|         )
  641|     if manifest["missing_compressed"]:
  642|         emit_integrity_event(
  643|             "STAGE1_COMPRESSED_OPTIONAL_ABSENT", Severity.INFO, "dataset_builder",
  644|             {"count": len(manifest["missing_compressed"])},
  645|         )
  646|     if manifest["missing_trades"]:
  647|         emit_integrity_event(
  648|             "STAGE1_TRADES_CSV_MISSING", Severity.WARNING, "dataset_builder",
  649|             {"count": len(manifest["missing_trades"])},
  650|         )
  651| 
  652|     # 2. Effective scope
  653|     if cfg.market_scope == "auto":
  654|         effective_scope = resolve_auto_scope([p["instrument"] for p in manifest["pairs"]])
  655|         log.info("auto-scope resolved → %s", effective_scope)
  656|     else:
  657|         effective_scope = cfg.market_scope
  658| 
  659|     # 3. Per-run shard generation
  660|     ledger = RejectionLedger()
  661|     accepted_count = 0
  662|     instrument_accepted: dict = {}
  663|     rejected_instruments: set = set()
  664|     per_instrument_stats: dict = {}
  665|     bucket_counts_rr: dict = {}
  666|     bucket_counts_dur: dict = {}
  667|     regime_counts: dict = {}
  668|     replay_ready_count = 0
  669| 
  670|     shard_dir = cfg.reports_dir / ".stage1_shards"
  671|     if shard_dir.exists():
  672|         shutil.rmtree(shard_dir, ignore_errors=True)
  673|     shard_dir.mkdir(parents=True, exist_ok=True)
  674| 
  675|     instrument_shards: dict = {}
  676| 
  677|     for pair in manifest["pairs"]:
  678|         instrument = pair["instrument"]
  679|         run_id = pair["run_id"]
  680|         opp_path = Path(pair["opportunities"])
  681| 
  682|         # Coarse scope filter (folder-name based, before opening the file).
  683|         if cfg.instruments_override is not None:
  684|             if instrument not in cfg.instruments_override:
  685|                 ledger.out_of_scope += _count_records_quick(opp_path)
  686|                 rejected_instruments.add(instrument)
  687|                 continue
  688|         elif not classify_scope(instrument, effective_scope):
  689|             ledger.out_of_scope += _count_records_quick(opp_path)
  690|             rejected_instruments.add(instrument)
  691|             continue
  692| 
  693|         shard_path = shard_dir / f"{instrument}__{run_id}.shard.jsonl"
  694|         seen_in_run: set = set()
  695|         # Buffer (sort_key, serialized_line) per shard so the final
  696|         # heapq.merge sees pre-sorted shards. Per-shard memory is bounded
  697|         # by a single (instrument, run_id) — far smaller than the global
  698|         # dataset and acceptable for offline tooling.
  699|         shard_buffer: list = []
  700|         for line_no, raw, parse_err in iter_opportunities(opp_path):
  701|             if parse_err is not None:
  702|                 ledger.malformed_json += 1
  703|                 ledger.add_sample("malformed_json", {
  704|                     "path": str(opp_path).replace("\\", "/"),
  705|                     "line": line_no,
  706|                     "err": parse_err[:120],
  707|                 })
  708|                 continue
  709| 
  710|             # Per-record scope re-check (catches mis-foldered records).
  711|             rec_inst = raw.get("instrument", instrument) if isinstance(raw, dict) else instrument
  712|             if cfg.instruments_override is not None and rec_inst not in cfg.instruments_override:
  713|                 ledger.out_of_scope += 1
  714|                 rejected_instruments.add(rec_inst)
  715|                 continue
  716|             if cfg.instruments_override is None and not classify_scope(rec_inst, effective_scope):
  717|                 ledger.out_of_scope += 1
  718|                 rejected_instruments.add(rec_inst)
  719|                 continue
  720| 
  721|             ok, reason, normalized = validate_record_shape(raw, cfg.validation_level)
  722|             if not ok:
  723|                 _inc_ledger(ledger, reason)
  724|                 ledger.add_sample(reason, {"line": line_no, "instrument": rec_inst})
  725|                 continue
  726| 
  727|             record, rej = transform_record(
  728|                 raw, normalized,
  729|                 {
  730|                     "run_id": run_id,
  731|                     "line_no": line_no,
  732|                     "path": str(opp_path).replace("\\", "/"),
  733|                 },
  734|                 cfg.min_feature_quality,
  735|             )
  736|             if record is None:
  737|                 _inc_ledger(ledger, rej or "schema_mismatch")
  738|                 continue
  739| 
  740|             dup_key = (
  741|                 record["instrument"],
  742|                 record["timestamp"],
  743|                 record["direction"],
  744|                 round(record["entry"], 8),
  745|                 round(record["sl"], 8),
  746|                 record["metadata"]["source_run_id"],
  747|             )
  748|             if dup_key in seen_in_run:
  749|                 ledger.duplicate += 1
  750|                 continue
  751|             seen_in_run.add(dup_key)
  752| 
  753|             sort_key = (
  754|                 record["timestamp"],
  755|                 record["metadata"]["source_run_id"],
  756|                 record["metadata"]["source_line_no"],
  757|                 record["direction"],
  758|             )
  759|             shard_buffer.append((sort_key, json.dumps(record, sort_keys=True)))
  760|             accepted_count += 1
  761|             if record["metadata"]["replay_ready"]:
  762|                 replay_ready_count += 1
  763|             instrument_accepted[rec_inst] = instrument_accepted.get(rec_inst, 0) + 1
  764| 
  765|             bucket_counts_rr[record["rr_bucket_label"]] = (
  766|                 bucket_counts_rr.get(record["rr_bucket_label"], 0) + 1
  767|             )
  768|             bucket_counts_dur[record["duration_bucket_label"]] = (
  769|                 bucket_counts_dur.get(record["duration_bucket_label"], 0) + 1
  770|             )
  771|             regime_counts[record["regime"]] = regime_counts.get(record["regime"], 0) + 1
  772| 
  773|             pis = per_instrument_stats.setdefault(rec_inst, {
  774|                 "n": 0, "sum_rr": 0.0, "wins": 0, "sum_dur": 0,
  775|                 "sum_quality": 0.0, "regimes": {}, "rr_buckets": {},
  776|                 "replay_ready": 0,
  777|             })
  778|             pis["n"] += 1
  779|             pis["sum_rr"] += record["rr_achieved"]
  780|             pis["wins"] += record["win_flag"]
  781|             pis["sum_dur"] += record["duration_candles"]
  782|             pis["sum_quality"] += record["metadata"]["feature_quality"]
  783|             pis["regimes"][record["regime"]] = pis["regimes"].get(record["regime"], 0) + 1
  784|             pis["rr_buckets"][record["rr_bucket_label"]] = pis["rr_buckets"].get(
  785|                 record["rr_bucket_label"], 0
  786|             ) + 1
  787|             if record["metadata"]["replay_ready"]:
  788|                 pis["replay_ready"] += 1
  789| 
  790|         # Sort the shard buffer and flush to disk so heapq.merge sees
  791|         # a pre-sorted input. Per-shard memory is bounded by the size of
  792|         # one (instrument, run_id) — acceptable for offline tooling.
  793|         shard_buffer.sort(key=lambda t: t[0])
  794|         with shard_path.open("w", encoding="utf-8", newline="\n") as shard_fh:
  795|             for _, line in shard_buffer:
  796|                 shard_fh.write(line + "\n")
  797|         del shard_buffer
  798| 
  799|         instrument_shards.setdefault(instrument, []).append(shard_path)
  800| 
  801|     # 4. External merge → final atomic write
  802|     output_path = cfg.output_path(effective_scope)
  803|     sha = _merge_shards_to_final(instrument_shards, output_path)
  804| 
  805|     # 5. Clean shards (keep them on debug if STAGE1_KEEP_SHARDS=1)
  806|     if not os.environ.get("STAGE1_KEEP_SHARDS"):
  807|         shutil.rmtree(shard_dir, ignore_errors=True)
  808| 
  809|     # 6. Reports
  810|     duration_sec = round(time.time() - started, 3)
  811|     integrity = _build_integrity_report(
  812|         cfg, manifest, sha, str(output_path).replace("\\", "/"),
  813|         accepted_count, ledger, bucket_counts_rr, bucket_counts_dur,
  814|         regime_counts, instrument_accepted, duration_sec,
  815|         effective_scope, replay_ready_count,
  816|     )
  817|     integrity_path = cfg.reports_dir / "integrity_report.json"
  818|     _write_json_atomic(integrity_path, integrity)
  819| 
  820|     summary_path = cfg.reports_dir / "instrument_summary.csv"
  821|     _write_instrument_summary_csv(summary_path, per_instrument_stats)
  822| 
  823|     scope_summary_path = cfg.reports_dir / "scope_summary.json"
  824|     _write_json_atomic(scope_summary_path, {
  825|         "scope": effective_scope,
  826|         "rules": {k: list(v) for k, v in SCOPE_PATTERNS.items()},
  827|         "accepted_count": accepted_count,
  828|         "rejected_count": ledger.out_of_scope,
  829|         "accepted_instruments": sorted(instrument_accepted.keys()),
  830|         "rejected_instruments": sorted(rejected_instruments),
  831|     })
  832| 
  833|     log.info(
  834|         "stage1 build complete | accepted=%d rejected=%d replay_ready=%d sha=%s | %ss",
  835|         accepted_count, ledger.total(), replay_ready_count, sha[:12], duration_sec,
  836|     )
  837| 
  838|     return BuildResult(
  839|         output_path=output_path,
  840|         output_sha256=sha,
  841|         integrity_report_path=integrity_path,
  842|         instrument_summary_path=summary_path,
  843|         input_manifest_path=manifest_path,
  844|         scope_summary_path=scope_summary_path,
  845|         accepted=accepted_count,
  846|         rejected=ledger,
  847|         effective_scope=effective_scope,
  848|     )

### training.stage1_dataset_builder:resolve_auto_scope  (src/training/stage1_dataset_builder.py:279-292)
  279| def resolve_auto_scope(instruments: list) -> str:
  280|     """Resolve ``--market-scope auto`` by inspecting discovered instruments.
  281| 
  282|     Returns ``crypto`` if every instrument matches crypto patterns, ``forex`` if
  283|     every instrument matches forex patterns, else ``all``.
  284|     """
  285|     if not instruments:
  286|         return "crypto"
  287|     inst_set = set(instruments)
  288|     if all(classify_scope(i, "crypto") for i in inst_set):
  289|         return "crypto"
  290|     if all(classify_scope(i, "forex") for i in inst_set):
  291|         return "forex"
  292|     return "all"

### training.stage1_dataset_builder:classify_scope  (src/training/stage1_dataset_builder.py:268-276)
  268| def classify_scope(instrument: str, scope: str) -> bool:
  269|     """True if ``instrument`` falls within ``scope``. ``all`` accepts everything."""
  270|     if scope in ("all", "auto"):
  271|         return True
  272|     patterns = SCOPE_PATTERNS.get(scope)
  273|     if not patterns:
  274|         return True
  275|     inst_upper = (instrument or "").upper()
  276|     return any(fnmatch.fnmatchcase(inst_upper, p) for p in patterns)

### training.stage1_dataset_builder:_count_records_quick  (src/training/stage1_dataset_builder.py:568-574)
  568| def _count_records_quick(path: Path) -> int:
  569|     """Best-effort line count minus the header. Used for out-of-scope tallies."""
  570|     try:
  571|         with path.open("r", encoding="utf-8", errors="replace") as fh:
  572|             return max(0, sum(1 for line in fh if line.strip()) - 1)
  573|     except OSError:
  574|         return 0

### training.stage1_dataset_builder:iter_opportunities  (src/training/stage1_dataset_builder.py:548-565)
  548| def iter_opportunities(path: Path) -> Iterator:
  549|     """Yield (line_no, parsed_or_None, parse_error_or_None). Skips run_header lines.
  550| 
  551|     Line numbers are 1-based and reflect the position in the source file.
  552|     """
  553|     with path.open("r", encoding="utf-8", errors="replace") as fh:
  554|         for line_no, line in enumerate(fh, start=1):
  555|             stripped = line.strip()
  556|             if not stripped:
  557|                 continue
  558|             try:
  559|                 rec = json.loads(stripped)
  560|             except json.JSONDecodeError as exc:
  561|                 yield line_no, None, str(exc)
  562|                 continue
  563|             if is_run_header(rec):
  564|                 continue
  565|             yield line_no, rec, None

### training.stage1_dataset_builder:validate_record_shape  (src/training/stage1_dataset_builder.py:417-458)
  417| def validate_record_shape(rec, validation_level: str = "WARN") -> tuple:
  418|     """Hard schema checks. Returns (ok, reason, normalized) where normalized is
  419|     {"features": dict[str, float], "extra_features": dict} on success."""
  420|     if not isinstance(rec, dict):
  421|         return False, "malformed_json", None
  422| 
  423|     if "timestamp" not in rec or "instrument" not in rec:
  424|         return False, "schema_mismatch", None
  425| 
  426|     if "rr_achieved" not in rec and "pnl_rr_net" not in rec:
  427|         return False, "no_outcome", None
  428| 
  429|     feats = rec.get("features")
  430|     if not isinstance(feats, dict):
  431|         return False, "missing_features", None
  432| 
  433|     missing = CANONICAL_KEY_SET - feats.keys()
  434|     if missing:
  435|         return False, "missing_features", None
  436| 
  437|     canonical: dict = {}
  438|     extras: dict = {}
  439|     for k, v in feats.items():
  440|         if k in CANONICAL_KEY_SET:
  441|             try:
  442|                 canonical[k] = float(v) if v is not None else 0.0
  443|             except (TypeError, ValueError):
  444|                 if validation_level == "STRICT":
  445|                     return False, "type_mismatch", None
  446|                 canonical[k] = 0.0
  447|         else:
  448|             extras[k] = v
  449| 
  450|     # Type-mismatch sentinel checks under STRICT — values outside known ranges
  451|     # for known-categorical features should fail in STRICT mode.
  452|     if validation_level == "STRICT":
  453|         # session is encoded as 0.0..3.0 or SESSION_UNKNOWN=-1.0
  454|         sess = canonical.get("session", 0.0)
  455|         if sess not in (-1.0, 0.0, 1.0, 2.0, 3.0):
  456|             return False, "type_mismatch", None
  457| 
  458|     return True, "", {"features": canonical, "extra_features": extras}
STUBS (callees outside this flow - signature + first docstring line only)
- training.stage1_dataset_builder:discover_inputs  src/training/stage1_dataset_builder.py:228  `def discover_inputs(cfg: BuilderConfig) -> dict:`  - Build the input manifest. Opportunities is required; trades.csv and
- training.stage1_dataset_builder:_write_json_atomic  src/training/stage1_dataset_builder.py:600  `def _write_json_atomic(path: Path, data) -> None:`
- utils.integrity_events:emit_integrity_event  src/utils/integrity_events.py:50  `def emit_integrity_event(`  - Append one integrity event to logs/integrity_events.jsonl.
- training.stage1_dataset_builder:transform_record  src/training/stage1_dataset_builder.py:461  `def transform_record(`  - Enrich a normalized record. Returns (record_or_None, rejection_reason).
- training.stage1_dataset_builder:_merge_shards_to_final  src/training/stage1_dataset_builder.py:858  `def _merge_shards_to_final(instrument_shards: dict, output_path: Path) -> str:`  - heapq.merge per instrument, alphabetical across instruments.
- training.stage1_dataset_builder:_build_integrity_report  src/training/stage1_dataset_builder.py:919  `def _build_integrity_report(`
- training.stage1_dataset_builder:_write_instrument_summary_csv  src/training/stage1_dataset_builder.py:891  `def _write_instrument_summary_csv(path: Path, stats: dict) -> None:`
- training.stage1_dataset_builder:RejectionLedger.add_sample  src/training/stage1_dataset_builder.py:152  `def add_sample(self, reason: str, snippet: dict) -> None:`
- training.stage1_dataset_builder:BuilderConfig.output_path  src/training/stage1_dataset_builder.py:132  `def output_path(self, effective_scope: str | None = None) -> Path:`
TRIVIAL (omitted, <= 4 lines): is_run_header, _inc_ledger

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


============================== PACKET C-0191 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0191 (tier C) - root training.stage1_dataset_builder:main
- Intended behaviour (spec):
  [training] (authority: docs/topics/training-calibration.md; CLAUDE.md 1, 4, 6.5; F-001)
  - Training is OFFLINE: mine paired records -> fit -> Phase-5 calibration gate -> register -> promote only if it beats the active model by the GOV-3 margin (PROMOTION_MARGIN 2%). No automated live re-training loop exists.
  - Phase-5 hard gate: corr >= 0.10, calibration error <= 0.25, CV-stable, >= 30 validation samples; a rejected calibration raises (no silent registration).
  - Dataset/label quality: stream `outcome`/rr_achieved labels are F-022-contaminated; clean labels come from forward_walk(intrabar_fixed).
  [training.stage1_dataset_builder] (authority: src/training/stage1_dataset_builder.py module docstring)
  - Reads opportunities.jsonl per (instrument, run_id), enriches with regime / RR-bucket / duration-bucket / win_flag / feature_quality / replay_ready, rejects malformed or low-quality records, and writes a DETERMINISTIC per-scope JSONL dataset plus four integrity reports. Pipeline: discovery -> validation -> transform -> shard write -> external merge -> hash -> reports; memory bound per instrument-run.
  - opportunities.jsonl is a DETECTION STREAM, not a trade ledger (F-022).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _parse_args -> discover_inputs -> _glob_opportunities -> _iter_sorted_dirs -> _glob_trades_csv -> _glob_compressed -> _write_json_atomic
- Called from: training.stage1_dataset_builder:build_dataset

CODE (only these functions are under review; STUBS are context only)
### training.stage1_dataset_builder:main  (src/training/stage1_dataset_builder.py:1012-1026)
 1012| def main(argv=None) -> int:
 1013|     cfg, dry_run = _parse_args(argv)
 1014|     if dry_run:
 1015|         manifest = discover_inputs(cfg)
 1016|         cfg.reports_dir.mkdir(parents=True, exist_ok=True)
 1017|         _write_json_atomic(cfg.reports_dir / "input_manifest.json", manifest)
 1018|         log.info("dry-run: discovered %d pairs", manifest["n_pairs"])
 1019|         return 0
 1020|     result = build_dataset(cfg)
 1021|     log.info("output: %s", result.output_path)
 1022|     log.info("output_sha256: %s", result.output_sha256)
 1023|     log.info("integrity_report: %s", result.integrity_report_path)
 1024|     log.info("instrument_summary: %s", result.instrument_summary_path)
 1025|     log.info("scope_summary: %s", result.scope_summary_path)
 1026|     return 0

### training.stage1_dataset_builder:_parse_args  (src/training/stage1_dataset_builder.py:970-1009)
  970| def _parse_args(argv) -> tuple:
  971|     p = argparse.ArgumentParser(description="Stage-1 Truth Dataset Builder")
  972|     p.add_argument("--jsonl-root", default="logs")
  973|     p.add_argument("--csv-root", default="results")
  974|     p.add_argument("--output-dir", default="data")
  975|     p.add_argument("--reports-dir", default="reports")
  976|     p.add_argument("--market-scope", choices=["auto", "crypto", "forex", "all"],
  977|                    default="crypto")
  978|     p.add_argument("--validation-level", choices=["STRICT", "WARN", "LENIENT"],
  979|                    default="WARN")
  980|     p.add_argument("--strict-layout", action="store_true")
  981|     p.add_argument("--min-feature-quality", type=float, default=0.70)
  982|     p.add_argument("--instruments", default=None,
  983|                    help="Comma-separated whitelist (overrides scope)")
  984|     p.add_argument("--dry-run", action="store_true",
  985|                    help="Discovery + manifest only, no records emitted")
  986|     p.add_argument("--verbose", action="store_true")
  987|     args = p.parse_args(argv)
  988| 
  989|     logging.basicConfig(
  990|         level=logging.DEBUG if args.verbose else logging.INFO,
  991|         format="%(asctime)s %(levelname)s %(name)s — %(message)s",
  992|     )
  993| 
  994|     instruments = None
  995|     if args.instruments:
  996|         instruments = tuple(s.strip() for s in args.instruments.split(",") if s.strip())
  997| 
  998|     cfg = BuilderConfig(
  999|         jsonl_root=Path(args.jsonl_root),
 1000|         csv_root=Path(args.csv_root),
 1001|         output_dir=Path(args.output_dir),
 1002|         reports_dir=Path(args.reports_dir),
 1003|         market_scope=args.market_scope,
 1004|         validation_level=args.validation_level,
 1005|         strict_layout=args.strict_layout,
 1006|         min_feature_quality=args.min_feature_quality,
 1007|         instruments_override=instruments,
 1008|     )
 1009|     return cfg, args.dry_run

### training.stage1_dataset_builder:discover_inputs  (src/training/stage1_dataset_builder.py:228-263)
  228| def discover_inputs(cfg: BuilderConfig) -> dict:
  229|     """Build the input manifest. Opportunities is required; trades.csv and
  230|     compressed.json are optional enrichment.
  231|     """
  232|     opps = _glob_opportunities(cfg.jsonl_root)
  233|     trades = _glob_trades_csv(cfg.csv_root)
  234|     compressed = _glob_compressed(cfg.jsonl_root)
  235| 
  236|     pairs: list = []
  237|     missing_trades: list = []
  238|     missing_compressed: list = []
  239|     for instrument, run_id, opp_path in opps:
  240|         key = (instrument, run_id)
  241|         trades_path = trades.get(key)
  242|         comp_path = compressed.get(key)
  243|         if trades_path is None:
  244|             missing_trades.append({"instrument": instrument, "run_id": run_id})
  245|         if comp_path is None:
  246|             missing_compressed.append({"instrument": instrument, "run_id": run_id})
  247|         pairs.append({
  248|             "instrument": instrument,
  249|             "run_id": run_id,
  250|             "opportunities": str(opp_path).replace("\\", "/"),
  251|             "trades_csv": str(trades_path).replace("\\", "/") if trades_path else None,
  252|             "compressed_json": str(comp_path).replace("\\", "/") if comp_path else None,
  253|         })
  254| 
  255|     return {
  256|         "jsonl_root": str(cfg.jsonl_root).replace("\\", "/"),
  257|         "csv_root":   str(cfg.csv_root).replace("\\", "/"),
  258|         "strict_layout": cfg.strict_layout,
  259|         "pairs": pairs,
  260|         "n_pairs": len(pairs),
  261|         "missing_trades": missing_trades,
  262|         "missing_compressed": missing_compressed,
  263|     }

### training.stage1_dataset_builder:_glob_opportunities  (src/training/stage1_dataset_builder.py:183-191)
  183| def _glob_opportunities(jsonl_root: Path) -> list:
  184|     """Return sorted list of (instrument, run_id, opp_path) tuples."""
  185|     out: list = []
  186|     for inst_dir in _iter_sorted_dirs(jsonl_root):
  187|         for run_dir in _iter_sorted_dirs(inst_dir):
  188|             opp = run_dir / "opportunities.jsonl"
  189|             if opp.exists():
  190|                 out.append((inst_dir.name, run_dir.name, opp))
  191|     return out

### training.stage1_dataset_builder:_glob_trades_csv  (src/training/stage1_dataset_builder.py:204-225)
  204| def _glob_trades_csv(csv_root: Path) -> dict:
  205|     """Map (instrument, run_id) → trades_csv path. Parses
  206|     ``run_{YYYYMMDD}_{HHMMSS}_{INSTRUMENT}`` and ``{INSTRUMENT}/{YYYYMMDD_HHMMSS}``
  207|     layouts.
  208|     """
  209|     out: dict = {}
  210|     if not csv_root.exists():
  211|         return out
  212|     for path in sorted(csv_root.rglob("*trades*.csv"), key=lambda p: str(p)):
  213|         parent = path.parent.name
  214|         instrument, run_id = "", ""
  215|         if parent.startswith("run_"):
  216|             parts = parent.split("_")
  217|             if len(parts) >= 4:
  218|                 run_id = "_".join(parts[1:3])
  219|                 instrument = "_".join(parts[3:])
  220|         else:
  221|             run_id = parent
  222|             instrument = path.parent.parent.name
  223|         if instrument and run_id:
  224|             out.setdefault((instrument, run_id), path)
  225|     return out

### training.stage1_dataset_builder:_glob_compressed  (src/training/stage1_dataset_builder.py:194-201)
  194| def _glob_compressed(jsonl_root: Path) -> dict:
  195|     out: dict = {}
  196|     for inst_dir in _iter_sorted_dirs(jsonl_root):
  197|         for run_dir in _iter_sorted_dirs(inst_dir):
  198|             comp = run_dir / "compressed.json"
  199|             if comp.exists():
  200|                 out[(inst_dir.name, run_dir.name)] = comp
  201|     return out

### training.stage1_dataset_builder:_write_json_atomic  (src/training/stage1_dataset_builder.py:600-606)
  600| def _write_json_atomic(path: Path, data) -> None:
  601|     path.parent.mkdir(parents=True, exist_ok=True)
  602|     tmp = path.with_suffix(path.suffix + ".tmp")
  603|     payload = json.dumps(data, indent=2, sort_keys=True, default=str)
  604|     with tmp.open("w", encoding="utf-8") as fh:
  605|         fh.write(payload)
  606|     os.replace(tmp, path)
STUBS (callees outside this flow - signature + first docstring line only)
- training.stage1_dataset_builder:build_dataset  src/training/stage1_dataset_builder.py:611  `def build_dataset(cfg: BuilderConfig) -> BuildResult:`  - Top-level entry point.
TRIVIAL (omitted, <= 4 lines): _iter_sorted_dirs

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


============================== PACKET C-0192 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0192 (tier C) - root training.trade_net_v2:make_neural_fn_v2
- Intended behaviour (spec):
  [training] (authority: docs/topics/training-calibration.md; CLAUDE.md 1, 4, 6.5; F-001)
  - Training is OFFLINE: mine paired records -> fit -> Phase-5 calibration gate -> register -> promote only if it beats the active model by the GOV-3 margin (PROMOTION_MARGIN 2%). No automated live re-training loop exists.
  - Phase-5 hard gate: corr >= 0.10, calibration error <= 0.25, CV-stable, >= 30 validation samples; a rejected calibration raises (no silent registration).
  - Dataset/label quality: stream `outcome`/rr_achieved labels are F-022-contaminated; clean labels come from forward_walk(intrabar_fixed).
  [training.trade_net_v2] (authority: src/training/trade_net_v2.py module docstring; F-005)
  - TradeNet v2: 3 independent sigmoid heads (p_tp1, p_tp2, p_survives_be); pure-numpy inference; composite tradenet_score = weighted blend consumed by FusionEngine.neural. BUILT but UNWIRED (F-005): the fusion neural slot is a permanent stub.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): TradeNetV2._load_v2_envelope
- Called from: training.trade_net_v2:TradeNetV2._resolve_and_load
KNOWN (already recorded - do NOT re-report these):
- F-005: TradeNet v2 is BUILT but unwired (fusion neural slot is a stub)
- F-029: Feature-pipeline `center=True` swing lookahead is benign for trade generation — the adversarial "FATAL leakage / kill the model" verdict is 

CODE (only these functions are under review; STUBS are context only)
### training.trade_net_v2:TradeNetV2._load_v2_envelope  (src/training/trade_net_v2.py:182-275)
  182|     def _load_v2_envelope(self, envelope: dict) -> None:
  183|         try:
  184|             from features.feature_schema import CANONICAL_FEATURE_DIM
  185|         except Exception:
  186|             CANONICAL_FEATURE_DIM = 38  # noqa: N806
  187| 
  188| 
  189|         feature_dim = int(envelope.get("feature_dim", 0))
  190|         if feature_dim != CANONICAL_FEATURE_DIM:
  191|             self._emit_event(
  192|                 "TRADENET_V2_FEATURE_DIM_MISMATCH", "CRITICAL",
  193|                 {
  194|                     "instrument": self.instrument,
  195|                     "envelope_feature_dim": feature_dim,
  196|                     "expected": CANONICAL_FEATURE_DIM,
  197|                     "model_path": str(self.model_path),
  198|                 },
  199|             )
  200|             self._enter_missing_mode()
  201|             return
  202| 
  203|         self._feature_names = list(envelope.get("feature_names") or [])
  204|         # Dimension and feature_names are not a semantic contract. An
  205|         # incompatible or absent stamp stays in missing mode: predict()
  206|         # returns None. It does not substitute a neutral score.
  207|         from features.semantic_equivalence import (
  208|             FeatureSemanticIncompatible,
  209|             require_artifact_compatible,
  210|         )
  211|         try:
  212|             require_artifact_compatible(
  213|                 self._feature_names,
  214|                 envelope.get("semantic_contract"),
  215|                 what="TradeNet v2 envelope",
  216|             )
  217|         except FeatureSemanticIncompatible as exc:
  218|             self._emit_event(
  219|                 "TRADENET_V2_SEMANTIC_INCOMPATIBLE", "CRITICAL",
  220|                 {
  221|                     "instrument": self.instrument,
  222|                     "status": exc.status,
  223|                     "model_path": str(self.model_path),
  224|                     "detail": str(exc),
  225|                 },
  226|             )
  227|             self._enter_missing_mode()
  228|             return
  229| 
  230|         # Trunk: list of {"type": "linear", "weight", "bias"} interleaved with
  231|         # {"type": "relu"} markers. We collect only linear layers — activation is
  232|         # implicit (relu after each linear except the last in trunk; heads have
  233|         # their own sigmoid applied in predict()).
  234|         trunk = []
  235|         for layer in envelope.get("trunk", []):
  236|             if not isinstance(layer, dict):
  237|                 continue
  238|             if layer.get("type") == "linear":
  239|                 w = np.asarray(layer["weight"], dtype=np.float32)
  240|                 b = np.asarray(layer["bias"], dtype=np.float32)
  241|                 trunk.append((w, b))
  242|         self._trunk = trunk
  243| 
  244|         # Heads: dict head_name -> {weight, bias}. weight shape (1, 16); bias (1,).
  245|         heads_raw = envelope.get("heads", {}) or {}
  246|         expected_heads = ("p_tp1", "p_tp2", "p_survives_be")
  247|         for hn in expected_heads:
  248|             h = heads_raw.get(hn)
  249|             if not isinstance(h, dict) or "weight" not in h or "bias" not in h:
  250|                 self._emit_event(
  251|                     "TRADENET_V2_HEAD_MISSING", "CRITICAL",
  252|                     {"instrument": self.instrument, "head": hn,
  253|                      "model_path": str(self.model_path)},
  254|                 )
  255|                 self._enter_missing_mode()
  256|                 return
  257|             w = np.asarray(h["weight"], dtype=np.float32)
  258|             b = np.asarray(h["bias"], dtype=np.float32)
  259|             self._heads[hn] = (w, b)
  260| 
  261|         scaler = envelope.get("scaler") or {}
  262|         if "mean" in scaler and "std" in scaler:
  263|             self._scaler_mean = np.asarray(scaler["mean"], dtype=np.float32)
  264|             self._scaler_std = np.asarray(scaler["std"], dtype=np.float32)
  265|         # std==0 protection
  266|         if self._scaler_std is not None:
  267|             self._scaler_std = np.where(self._scaler_std < 1e-8, 1.0, self._scaler_std)
  268| 
  269|         self._mode = "v2"
  270|         self.schema_version = SCHEMA_VERSION_V2
  271|         self.version = envelope.get("metadata", {}).get("version") or self.version
  272|         log.info(
  273|             "TradeNetV2: loaded v2 envelope path=%s instrument=%s heads=%s",
  274|             self.model_path, self.instrument, list(self._heads.keys()),
  275|         )
STUBS (callees outside this flow - signature + first docstring line only)
- training.trade_net_v2:TradeNetV2._emit_event  src/training/trade_net_v2.py:432  `def _emit_event(self, event: str, severity: str, payload: dict) -> None:`
- training.trade_net_v2:TradeNetV2._enter_missing_mode  src/training/trade_net_v2.py:163  `def _enter_missing_mode(self) -> None:`
- features.semantic_equivalence:require_artifact_compatible  src/features/semantic_equivalence.py:633  `def require_artifact_compatible(`  - Fail closed unless the artifact binding status is MATCH.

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

