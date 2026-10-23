
============================== PACKET C-0146 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0146 (tier C) - root cognitive.cognitive_bus:CognitiveBus._consume_loop
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): ReplayMemoryEngine._load_zone_registry -> ReplayMemoryEngine._discover_jsonl_files [i] -> ReplayMemoryEngine._parse_jsonl [i] -> projection_status -> manifest_path -> projection_path -> _fingerprint -> _sha256
- Called from: control_plane.run_trace_api:bars, replay.replay_memory_engine:ReplayMemoryEngine._load, research.evidence.driver:_load_cols, research.evidence.driver:run, research.sujan_manipulation.parquet_check:cross_check
KNOWN (already recorded - do NOT re-report these):
- F-012: ReplayMemory / CognitiveBus / Cluster / HMF are sidecar-only (zero spine consumption)

CODE (only these functions are under review; STUBS are context only)
### replay.replay_memory_engine:ReplayMemoryEngine._load_zone_registry  (src/replay/replay_memory_engine.py:307-313)
  307|     def _load_zone_registry(self) -> Optional[dict]:
  308|         if not self._zone_path.exists():
  309|             return None
  310|         try:
  311|             return json.loads(self._zone_path.read_text(encoding="utf-8"))
  312|         except Exception:
  313|             return None

### replay.replay_memory_engine:ReplayMemoryEngine._discover_jsonl_files  (src/replay/replay_memory_engine.py:315-326)
  315|     def _discover_jsonl_files(self) -> list:
  316|         """Find all opportunities.jsonl files under opps_dir (max 200 files)."""
  317|         if self._opps_dir.is_file():
  318|             return [self._opps_dir]
  319|         if not self._opps_dir.exists():
  320|             return []
  321|         found = []
  322|         for p in self._opps_dir.rglob("opportunities.jsonl"):
  323|             found.append(p)
  324|             if len(found) >= 200:
  325|                 break
  326|         return found

### replay.replay_memory_engine:ReplayMemoryEngine._parse_jsonl  (src/replay/replay_memory_engine.py:373-430)
  373|     def _parse_jsonl(self, path: Path, now_ts: float) -> List[ReplayRecord]:
  374|         records: List[ReplayRecord] = []
  375|         malformed = 0
  376|         valid = 0
  377| 
  378|         # Fast path: a FRESH Parquet projection was built from a source that already
  379|         # parsed cleanly and was verified record-for-record, so there is no corruption
  380|         # left to detect or report. Anything less than FRESH takes the raw-line path
  381|         # below, which keeps the line-numbered integrity reporting intact.
  382|         if projection_status(path) == FRESH:
  383|             for rec in iter_records(path):
  384|                 got = self._record_from(rec, now_ts)
  385|                 if got is not None:
  386|                     records.append(got)
  387|             return records
  388| 
  389|         with path.open("r", encoding="utf-8") as fh:
  390|             for lineno, line in enumerate(fh, 1):
  391|                 line = line.strip()
  392|                 if not line:
  393|                     continue
  394|                 # Separate JSON-parse failures (corruption) from record-shape
  395|                 # rejects (KeyError / ValueError) so only the former emits
  396|                 # integrity events.
  397|                 try:
  398|                     rec = json.loads(line)
  399|                     valid += 1
  400|                 except json.JSONDecodeError as exc:
  401|                     malformed += 1
  402|                     emit_integrity_event(
  403|                         "JSONL_CORRUPTION",
  404|                         "WARNING",
  405|                         "src.replay.replay_memory_engine",
  406|                         {
  407|                             "path":        str(path),
  408|                             "line_number": lineno,
  409|                             "raw_preview": line[:160],
  410|                             "error":       str(exc),
  411|                         },
  412|                     )
  413|                     continue
  414|                 got = self._record_from(rec, now_ts)
  415|                 if got is not None:
  416|                     records.append(got)
  417|         total = malformed + valid
  418|         if total and (malformed / total) > self._max_corruption_ratio:
  419|             emit_integrity_event(
  420|                 "JSONL_CORRUPTION_THRESHOLD_EXCEEDED",
  421|                 "ERROR",
  422|                 "src.replay.replay_memory_engine",
  423|                 {
  424|                     "path":             str(path),
  425|                     "malformed_lines":  malformed,
  426|                     "valid_lines":      valid,
  427|                     "corruption_ratio": malformed / total,
  428|                 },
  429|             )
  430|         return records

### utils.parquet_store:projection_status  (src/utils/parquet_store.py:121-143)
  121| def projection_status(src: "Path | str", *, strict: bool = False) -> str:
  122|     """FRESH / STALE / ABSENT / UNAVAILABLE for the projection of *src*.
  123| 
  124|     Default compares size+mtime (cheap on multi-GB corpora). `strict=True` re-hashes the
  125|     source — use it when correctness matters more than latency.
  126|     """
  127|     if not _PARQUET_AVAILABLE:
  128|         return UNAVAILABLE
  129|     src = Path(src)
  130|     mpath = manifest_path(src)
  131|     if not src.exists() or not mpath.exists() or not projection_path(src).exists():
  132|         return ABSENT
  133|     try:
  134|         manifest = json.loads(mpath.read_text(encoding="utf-8"))
  135|     except (OSError, json.JSONDecodeError):
  136|         return STALE
  137|     recorded = manifest.get("source", {})
  138|     current = _fingerprint(src, with_hash=strict)
  139|     if recorded.get("size") != current["size"] or recorded.get("mtime_ns") != current["mtime_ns"]:
  140|         return STALE
  141|     if strict and recorded.get("sha256") != current.get("sha256"):
  142|         return STALE
  143|     return FRESH

### utils.parquet_store:_fingerprint  (src/utils/parquet_store.py:113-118)
  113| def _fingerprint(path: Path, *, with_hash: bool) -> dict:
  114|     st = path.stat()
  115|     fp: dict[str, Any] = {"size": st.st_size, "mtime_ns": st.st_mtime_ns}
  116|     if with_hash:
  117|         fp["sha256"] = _sha256(path)
  118|     return fp

### utils.parquet_store:_sha256  (src/utils/parquet_store.py:102-110)
  102| def _sha256(path: Path) -> str:
  103|     h = hashlib.sha256()
  104|     with path.open("rb") as fh:
  105|         while True:
  106|             block = fh.read(_HASH_CHUNK)
  107|             if not block:
  108|                 break
  109|             h.update(block)
  110|     return h.hexdigest()
STUBS (callees outside this flow - signature + first docstring line only)
- utils.parquet_store:iter_records  src/utils/parquet_store.py:594  `def iter_records(`  - Stream records from *path*, preferring a FRESH Parquet projection.
- replay.replay_memory_engine:ReplayMemoryEngine._record_from  src/replay/replay_memory_engine.py:328  `def _record_from(self, rec: dict, now_ts: float) -> Optional[ReplayRecord]:`  - One raw opportunity dict -> ReplayRecord, or None if it is not usable.
- utils.integrity_events:emit_integrity_event  src/utils/integrity_events.py:50  `def emit_integrity_event(`  - Append one integrity event to logs/integrity_events.jsonl.
TRIVIAL (omitted, <= 4 lines): manifest_path, projection_path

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


============================== PACKET C-0147 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0147 (tier C) - root cognitive.cognitive_bus:CognitiveBus._consume_loop
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): ReplayMemoryEngine._assign_cluster -> ReplayRecord.__init__ [i] -> ReplayMemoryEngine._build_cluster_stats [i] -> ReplayMemoryEngine._zone_cluster_id -> ClusterStats.__init__ -> ReplayMemoryEngine._empty_result [i] -> ReplayMemoryEngine._centroid_similarity [i] -> RegistryWatcher.mark_loaded [i]
- Called from: engines.ema_momentum_kernel:EmaMomentumKernel.__init__, engines.ema_momentum_kernel:EmaMomentumKernel._ensure_registry, engines.live_engine:BitNetZoneGate.__init__, replay.replay_memory_engine:ReplayMemoryEngine._load, replay.replay_memory_engine:ReplayMemoryEngine._record_from
KNOWN (already recorded - do NOT re-report these):
- F-012: ReplayMemory / CognitiveBus / Cluster / HMF are sidecar-only (zero spine consumption)

CODE (only these functions are under review; STUBS are context only)
### replay.replay_memory_engine:ReplayMemoryEngine._assign_cluster  (src/replay/replay_memory_engine.py:467-513)
  467|     def _assign_cluster(self, features_dict: dict) -> int:
  468|         """
  469|         Assign cluster ID via nearest zone center. Falls back to 0.
  470| 
  471|         Centers are written by the producer (scripts/research/discover_zones.py)
  472|         in *weighted* feature space (each feature scaled by feature_weights before
  473|         K-Means), so the query vector must be weighted the same way before the
  474|         distance — otherwise raw OHLCV scale dominates and every record collapses
  475|         to cluster 0 (the 2026-06-02 RME repair; see docs/topics/replay-memory.md).
  476|         """
  477|         if self._zone_registry is None:
  478|             return 0
  479|         if "zones" not in self._zone_registry:
  480|             return 0
  481|         zones = self._zone_registry["zones"]
  482|         if not zones:
  483|             return 0
  484| 
  485|         if "feature_order" not in self._zone_registry:
  486|             return 0
  487|         feature_order = self._zone_registry["feature_order"]
  488|         weights = self._zone_registry["feature_weights"] if "feature_weights" in self._zone_registry else []
  489|         vec = [
  490|             float(features_dict[k]) if k in features_dict else 0.0
  491|             for k in feature_order
  492|         ]
  493|         if weights:
  494|             vec = [vec[i] * (weights[i] if i < len(weights) else 1.0) for i in range(len(vec))]
  495| 
  496|         best_id, best_dist = 0, float("inf")
  497|         for zone in zones:
  498|             if "center" in zone:
  499|                 center = zone["center"]
  500|             elif "centroid" in zone:
  501|                 center = zone["centroid"]
  502|             else:
  503|                 continue
  504|             if not center:
  505|                 continue
  506|             if "zone_id" not in zone:
  507|                 continue
  508|             n = min(len(vec), len(center))
  509|             d = sum((vec[i] - center[i]) ** 2 for i in range(n))
  510|             if d < best_dist:
  511|                 best_dist = d
  512|                 best_id   = int(zone["zone_id"])
  513|         return best_id

### replay.replay_memory_engine:ReplayRecord.__init__  (src/replay/replay_memory_engine.py:88-108)
   88|     def __init__(
   89|         self,
   90|         timestamp:   str,
   91|         instrument:  str,
   92|         direction:   str,
   93|         outcome:     str,
   94|         rr_achieved: float,
   95|         cluster_id:  int,
   96|         features:    list,
   97|         age_days:    float,
   98|         strategy_id: str = "",
   99|     ):
  100|         self.timestamp   = timestamp
  101|         self.instrument  = instrument
  102|         self.direction   = direction
  103|         self.outcome     = outcome
  104|         self.rr_achieved = rr_achieved
  105|         self.cluster_id  = cluster_id
  106|         self.features    = features
  107|         self.age_days    = age_days
  108|         self.strategy_id = strategy_id

### replay.replay_memory_engine:ReplayMemoryEngine._build_cluster_stats  (src/replay/replay_memory_engine.py:515-554)
  515|     def _build_cluster_stats(self) -> None:
  516|         cluster_records: Dict[int, list] = defaultdict(list)
  517|         for rec in self._records:
  518|             cluster_records[rec.cluster_id].append(rec)
  519| 
  520|         zone_reg  = self._zone_registry or {}
  521|         sv        = zone_reg.get("schema_version", "")
  522|         zones     = {self._zone_cluster_id(z, sv): z for z in zone_reg.get("zones", [])}
  523| 
  524|         for cid, recs in cluster_records.items():
  525|             cs           = ClusterStats(cid)
  526|             cs.n_samples = len(recs)
  527| 
  528|             rr_vals      = [r.rr_achieved for r in recs]
  529|             cs.mean_rr   = sum(rr_vals) / len(rr_vals)
  530|             variance     = sum((v - cs.mean_rr) ** 2 for v in rr_vals) / max(len(rr_vals), 1)
  531|             cs.std_rr    = math.sqrt(variance)
  532| 
  533|             wins         = sum(1 for r in recs if r.rr_achieved >= 1.0)
  534|             cs.win_rate  = wins / cs.n_samples
  535| 
  536|             outcome_counts: Dict[str, int] = defaultdict(int)
  537|             for r in recs:
  538|                 outcome_counts[r.outcome] += 1
  539|             cs.failure_modes = dict(outcome_counts)
  540| 
  541|             traps              = sum(1 for r in recs if r.outcome == "SL_HIT" and r.rr_achieved < 0)
  542|             cs.trap_frequency  = traps / cs.n_samples
  543|             cs.staleness_days  = sum(r.age_days for r in recs) / cs.n_samples
  544| 
  545|             if cid in zones and zones[cid].get("centroid"):
  546|                 cs.centroid = zones[cid]["centroid"]
  547|             elif recs and recs[0].features:
  548|                 n_feat      = len(recs[0].features)
  549|                 cs.centroid = [
  550|                     sum(r.features[i] for r in recs if i < len(r.features)) / cs.n_samples
  551|                     for i in range(n_feat)
  552|                 ]
  553| 
  554|             self._cluster_stats[cid] = cs

### replay.replay_memory_engine:ReplayMemoryEngine._zone_cluster_id  (src/replay/replay_memory_engine.py:447-465)
  447|     def _zone_cluster_id(zone: dict, schema_version: str) -> int:
  448|         """
  449|         Integer cluster id for a zone, dispatched by schema_version (explicit, fail-fast).
  450| 
  451|         Two registry schemas are officially in use and intentionally coexist:
  452|           schema_version="zone_v1"     → zone["zone_id"] is already an int
  453|                                           (RME per-instrument / models/replay/*.json)
  454|           schema_version="v2_gaussian" → zone["id"] is a "zone_N" string; the cluster id
  455|                                           is the trailing int (default models/zone_registry.json)
  456| 
  457|         Per §6.5 (no silent defaults), an unknown schema raises rather than guessing —
  458|         the caller's fail-open wrapper logs it as a load failure instead of corrupting
  459|         cluster ids with a hidden 0.
  460|         """
  461|         if schema_version == "zone_v1":
  462|             return int(zone["zone_id"])
  463|         if schema_version == "v2_gaussian":
  464|             return int(str(zone["id"]).rsplit("_", 1)[-1])
  465|         raise ValueError(f"ReplayMemory: unknown zone registry schema_version={schema_version!r}")

### replay.replay_memory_engine:ClusterStats.__init__  (src/replay/replay_memory_engine.py:119-128)
  119|     def __init__(self, cluster_id: int):
  120|         self.cluster_id    = cluster_id
  121|         self.n_samples     = 0
  122|         self.win_rate      = 0.0
  123|         self.mean_rr       = 0.0
  124|         self.std_rr        = 0.0
  125|         self.failure_modes: dict = {}
  126|         self.trap_frequency = 0.0
  127|         self.staleness_days = 0.0
  128|         self.centroid:      list = []

### replay.replay_memory_engine:ReplayMemoryEngine._empty_result  (src/replay/replay_memory_engine.py:601-613)
  601|     def _empty_result(self, cluster_id: int, reason: str = "") -> dict:
  602|         return {
  603|             "similarity_score":    0.0,
  604|             "matched_cluster":     cluster_id,
  605|             "historical_winrate":  0.5,
  606|             "historical_rr":       0.0,
  607|             "failure_modes":       [],
  608|             "sample_size":         0,
  609|             "replay_density":      0.0,
  610|             "cluster_stability":   0.5,
  611|             "temporal_confidence": 0.0,
  612|             "_reason":             reason,
  613|         }

### replay.replay_memory_engine:ReplayMemoryEngine._centroid_similarity  (src/replay/replay_memory_engine.py:556-563)
  556|     def _centroid_similarity(self, vec: list, centroid: list) -> float:
  557|         if not centroid or not vec:
  558|             return 0.5
  559|         n     = min(len(vec), len(centroid))
  560|         dot   = sum(vec[i] * centroid[i] for i in range(n))
  561|         nv    = math.sqrt(sum(x ** 2 for x in vec[:n]))    or 1e-12
  562|         nc    = math.sqrt(sum(x ** 2 for x in centroid[:n])) or 1e-12
  563|         return max(0.0, min(1.0, dot / (nv * nc)))

### utils.registry_refresh:RegistryWatcher.mark_loaded  (src/utils/registry_refresh.py:65-75)
   65|     def mark_loaded(self) -> None:
   66|         """Latch the current mtime without signalling a reload.
   67| 
   68|         Useful when the caller's __init__ does an initial load and wants to
   69|         skip the first ``needs_reload()`` lazy-latch.
   70|         """
   71|         try:
   72|             self._last_mtime = self._path.stat().st_mtime
   73|             self._first_check = False
   74|         except OSError:
   75|             pass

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


============================== PACKET C-0228 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0228 (tier C) - root cognitive.cognitive_bus:CognitiveBus._consume_loop
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): iter_records -> _iter_jsonl_projected -> iter_jsonl -> _load_manifest -> _physical_columns -> _decode_row -> ReplayMemoryEngine._record_from [i] -> ReplayMemoryEngine._age_days
- Called from: control_plane.run_trace_api:bars, replay.replay_memory_engine:ReplayMemoryEngine._parse_jsonl, replay.timing_reconstructor:iter_jsonl, research.adapters.structural_event_source:harvest, research.evidence.driver:_load_surface
KNOWN (already recorded - do NOT re-report these):
- F-012: ReplayMemory / CognitiveBus / Cluster / HMF are sidecar-only (zero spine consumption)

CODE (only these functions are under review; STUBS are context only)
### utils.parquet_store:iter_records  (src/utils/parquet_store.py:594-624)
  594| def iter_records(
  595|     path: "Path | str",
  596|     *,
  597|     columns: "Sequence[str] | None" = None,
  598|     strict: bool = False,
  599| ) -> Iterator[dict]:
  600|     """Stream records from *path*, preferring a FRESH Parquet projection.
  601| 
  602|     This is the single seam readers migrate to. It is a drop-in for `iter_jsonl` except
  603|     that `columns` prunes the read to those top-level keys — the reason the projection
  604|     exists at all. Any condition that makes the projection untrustworthy (missing pyarrow,
  605|     no projection, source moved on, unreadable sidecar) falls back to the JSONL source, so
  606|     a caller can never be served data its source does not contain.
  607|     """
  608|     src = Path(path)
  609|     status = projection_status(src, strict=strict)
  610|     if status != FRESH:
  611|         if status == STALE:
  612|             logger.debug("iter_records: stale projection for %s -> reading JSONL", src)
  613|         yield from _iter_jsonl_projected(src, columns)
  614|         return
  615|     try:
  616|         plan = _load_manifest(src)["columns"]
  617|         keys = [k for k in (columns if columns is not None else plan.keys()) if k in plan]
  618|         dataset = ds.dataset(projection_path(src), format="parquet")
  619|         for batch in dataset.to_batches(columns=_physical_columns(plan, keys)):
  620|             for row in batch.to_pylist():
  621|                 yield _decode_row(row, plan, keys)
  622|     except Exception as exc:  # noqa: BLE001 - a broken projection must never block a read
  623|         logger.warning("iter_records: projection unusable for %s (%s) -> JSONL", src, exc)
  624|         yield from _iter_jsonl_projected(src, columns)

### utils.parquet_store:_iter_jsonl_projected  (src/utils/parquet_store.py:584-591)
  584| def _iter_jsonl_projected(src: Path, columns: "Sequence[str] | None") -> Iterator[dict]:
  585|     """JSONL fallback that honours `columns`, so both paths return identical shapes."""
  586|     if columns is None:
  587|         yield from iter_jsonl(src)
  588|         return
  589|     wanted = list(columns)
  590|     for rec in iter_jsonl(src):
  591|         yield {k: rec[k] for k in wanted if k in rec}

### utils.jsonl_writer:iter_jsonl  (src/utils/jsonl_writer.py:54-67)
   54| def iter_jsonl(path: "Path | str") -> Iterator[dict]:
   55|     """Stream well-formed JSON lines (memory-friendly for large ledgers)."""
   56|     p = Path(path)
   57|     if not p.exists():
   58|         return
   59|     with p.open("r", encoding="utf-8") as fh:
   60|         for line in fh:
   61|             line = line.strip()
   62|             if not line:
   63|                 continue
   64|             try:
   65|                 yield json.loads(line)
   66|             except json.JSONDecodeError:
   67|                 logger.debug("iter_jsonl: skipping corrupt line in %s", p)

### utils.parquet_store:_physical_columns  (src/utils/parquet_store.py:534-550)
  534| def _physical_columns(plan: dict, wanted: "Sequence[str] | None") -> "list[str] | None":
  535|     if wanted is None:
  536|         return None
  537|     cols: list[str] = []
  538|     for key in wanted:
  539|         entry = plan.get(key)
  540|         if entry is None:
  541|             continue
  542|         if entry["policy"] == _FLATTEN:
  543|             cols.extend(f"{key}.{c}" for c in entry["children"])
  544|         else:
  545|             cols.append(key)
  546|         if entry.get("mask"):
  547|             cols.append(f"{key}.{_PRESENT_SUFFIX}")
  548|         if entry.get("null_mask"):
  549|             cols.append(f"{key}.{_NULL_SUFFIX}")
  550|     return cols

### utils.parquet_store:_decode_row  (src/utils/parquet_store.py:553-581)
  553| def _decode_row(row: dict, plan: dict, keys: Iterable[str]) -> dict:
  554|     out: dict[str, Any] = {}
  555|     for key in keys:
  556|         entry = plan[key]
  557|         policy = entry["policy"]
  558|         if entry.get("mask") and not row.get(f"{key}.{_PRESENT_SUFFIX}"):
  559|             continue  # the key was absent in the source record
  560|         if entry.get("null_mask") and row.get(f"{key}.{_NULL_SUFFIX}"):
  561|             out[key] = None  # present, but an explicit null parent -- not an all-null dict
  562|             continue
  563|         if policy == _FLATTEN:
  564|             out[key] = {c: row.get(f"{key}.{c}") for c in entry["children"]}
  565|             continue
  566|         value = row.get(key)
  567|         if value is None:
  568|             # A mask that survived the check above says "present", so this is an explicit
  569|             # null. Without a mask, `always_present` is what disambiguates: an unmasked
  570|             # always-present column can only be an explicit null, while an unmasked
  571|             # sometimes-absent column never carries one.
  572|             if entry.get("mask") or entry.get("always_present"):
  573|                 out[key] = None
  574|             continue
  575|         if policy == _JSON:
  576|             out[key] = json.loads(value)
  577|         elif policy == _LIST_F64:
  578|             out[key] = list(value)
  579|         else:
  580|             out[key] = value
  581|     return out

### replay.replay_memory_engine:ReplayMemoryEngine._record_from  (src/replay/replay_memory_engine.py:328-371)
  328|     def _record_from(self, rec: dict, now_ts: float) -> Optional[ReplayRecord]:
  329|         """One raw opportunity dict -> ReplayRecord, or None if it is not usable.
  330| 
  331|         Shared by the JSONL and Parquet read paths so the two cannot drift. Shape
  332|         rejects (KeyError / ValueError) are silent here by design — only JSON-parse
  333|         failures count as corruption, and those can only happen on the JSONL path.
  334|         """
  335|         try:
  336|             if rec.get("type") == "run_header":
  337|                 return None
  338|             if "features" not in rec:
  339|                 logger.info("%s", missing_reason("replay.record", ["features"]))
  340|                 return None
  341|             features_dict = rec["features"]
  342|             if not features_dict:
  343|                 return None
  344|             absent = missing_keys(rec, ["direction", "rr_achieved"])
  345|             if absent:
  346|                 logger.info("%s", missing_reason("replay.record", absent))
  347|                 return None
  348| 
  349|             age_days = self._age_days(rec.get("timestamp", ""), now_ts)
  350|             if age_days > self._staleness_threshold * 2:
  351|                 return None  # very stale — skip entirely
  352| 
  353|             cluster_id     = self._assign_cluster(features_dict)
  354|             features_list  = [float(v) for v in features_dict.values()]
  355| 
  356|             return ReplayRecord(
  357|                 timestamp   = str(rec.get("timestamp", "")),
  358|                 instrument  = str(rec.get("instrument", "")),
  359|                 direction   = str(rec["direction"]),
  360|                 outcome     = str(rec.get("outcome", "UNKNOWN")),
  361|                 rr_achieved = float(rec["rr_achieved"]),
  362|                 cluster_id  = cluster_id,
  363|                 features    = features_list,
  364|                 age_days    = age_days,
  365|                 # Phase D: backward-compatible — old records have no strategy key
  366|                 strategy_id = str(rec.get("strategy", {}).get("winning_id", "")
  367|                                  if isinstance(rec.get("strategy"), dict)
  368|                                  else rec.get("strategy_id", "")),
  369|             )
  370|         except (KeyError, ValueError):
  371|             return None

### replay.replay_memory_engine:ReplayMemoryEngine._age_days  (src/replay/replay_memory_engine.py:432-444)
  432|     def _age_days(self, ts_str: str, now_ts: float) -> float:
  433|         """Parse ISO or 'YYYY-MM-DD HH:MM:SS' timestamp and return age in days."""
  434|         if not ts_str:
  435|             return 0.0
  436|         import datetime
  437|         for fmt in ("%Y-%m-%dT%H:%M:%S", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d"):
  438|             try:
  439|                 dt    = datetime.datetime.strptime(ts_str[:19], fmt)
  440|                 dt_ts = dt.replace(tzinfo=datetime.timezone.utc).timestamp()
  441|                 return max(0.0, (now_ts - dt_ts) / 86400.0)
  442|             except ValueError:
  443|                 continue
  444|         return 0.0
STUBS (callees outside this flow - signature + first docstring line only)
- utils.parquet_store:projection_status  src/utils/parquet_store.py:121  `def projection_status(src: "Path | str", *, strict: bool = False) -> str:`  - FRESH / STALE / ABSENT / UNAVAILABLE for the projection of *src*.
- utils.parquet_store:projection_path  src/utils/parquet_store.py:89  `def projection_path(src: "Path | str") -> Path:`  - Sidecar location for *src*: `foo.jsonl` -> `foo.parquet` (file or dataset dir).
- utils.parquet_store:manifest_path  src/utils/parquet_store.py:94  `def manifest_path(src: "Path | str") -> Path:`  - Sidecar manifest for *src*: `foo.jsonl` -> `foo.parquet.manifest.json`.
- config_layer.strict_config:missing_reason  src/config_layer/strict_config.py:155  `def missing_reason(section_name: str, missing: Iterable[str]) -> str:`  - Reject reason for a trade whose payload lacks required values.
- config_layer.strict_config:missing_keys  src/config_layer/strict_config.py:148  `def missing_keys(payload: Mapping, keys: Iterable[str]) -> list[str]:`  - Trade-time check: the keys absent from ``payload`` (empty list = complete).
- replay.replay_memory_engine:ReplayMemoryEngine._assign_cluster  src/replay/replay_memory_engine.py:467  `def _assign_cluster(self, features_dict: dict) -> int:`  - Assign cluster ID via nearest zone center. Falls back to 0.
- replay.replay_memory_engine:ReplayRecord.__init__  src/replay/replay_memory_engine.py:88  `def __init__(`
TRIVIAL (omitted, <= 4 lines): _load_manifest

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


============================== PACKET C-0230 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0230 (tier C) - root cognitive.cognitive_bus:CognitiveBus._consume_loop
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): RegistryWatcher.needs_reload -> ReplayMemoryEngine.get_replay_features [i] -> ReplayMemoryEngine._cluster_drawdown -> ReplayMemoryEngine._failure_frequency -> ReplayMemoryEngine._trap_frequency -> ReplayMemoryEngine._transition_probability -> ReplayMemoryEngine._market_state_entropy
- Called from: cognitive.cognitive_bus:CognitiveBus._process, engines.ema_momentum_kernel:EmaMomentumKernel._ensure_registry, engines.live_engine:BitNetZoneGate.check, replay.replay_memory_engine:ReplayMemoryEngine.query
KNOWN (already recorded - do NOT re-report these):
- F-012: ReplayMemory / CognitiveBus / Cluster / HMF are sidecar-only (zero spine consumption)

CODE (only these functions are under review; STUBS are context only)
### utils.registry_refresh:RegistryWatcher.needs_reload  (src/utils/registry_refresh.py:46-63)
   46|     def needs_reload(self) -> bool:
   47|         """Return True iff the watched file's mtime advanced since last check.
   48| 
   49|         First call after construction returns False and latches the current
   50|         mtime. Missing file returns False.
   51|         """
   52|         try:
   53|             mtime = self._path.stat().st_mtime
   54|         except OSError:
   55|             return False
   56|         if self._first_check:
   57|             self._first_check = False
   58|             self._last_mtime = mtime
   59|             return False
   60|         if mtime > self._last_mtime:
   61|             self._last_mtime = mtime
   62|             return True
   63|         return False

### replay.replay_memory_engine:ReplayMemoryEngine.get_replay_features  (src/replay/replay_memory_engine.py:248-265)
  248|     def get_replay_features(self, cluster_id: int) -> dict:
  249|         """
  250|         Return replay-derived feature dict for TradeNet meta-cognition input.
  251| 
  252|         All values are float. Returns neutral defaults on failure.
  253|         """
  254|         result = self.query([], cluster_id)
  255|         return {
  256|             "historical_winrate":     result["historical_winrate"],
  257|             "historical_rr":          result["historical_rr"],
  258|             "historical_drawdown":    self._cluster_drawdown(cluster_id),
  259|             "cluster_stability":      result["cluster_stability"],
  260|             "replay_density":         result["replay_density"],
  261|             "failure_frequency":      self._failure_frequency(cluster_id),
  262|             "trap_frequency":         self._trap_frequency(cluster_id),
  263|             "transition_probability": self._transition_probability(cluster_id),
  264|             "market_state_entropy":   self._market_state_entropy(cluster_id),
  265|         }

### replay.replay_memory_engine:ReplayMemoryEngine._cluster_drawdown  (src/replay/replay_memory_engine.py:565-570)
  565|     def _cluster_drawdown(self, cluster_id: int) -> float:
  566|         recs = [r for r in self._records if r.cluster_id == cluster_id]
  567|         if not recs:
  568|             return 0.0
  569|         neg = [r.rr_achieved for r in recs if r.rr_achieved < 0]
  570|         return abs(sum(neg) / max(len(neg), 1)) if neg else 0.0

### replay.replay_memory_engine:ReplayMemoryEngine._market_state_entropy  (src/replay/replay_memory_engine.py:588-599)
  588|     def _market_state_entropy(self, cluster_id: int) -> float:
  589|         cs = self._cluster_stats.get(cluster_id)
  590|         if cs is None or cs.n_samples == 0:
  591|             return 1.0
  592|         total   = cs.n_samples
  593|         entropy = 0.0
  594|         for count in cs.failure_modes.values():
  595|             p = count / total
  596|             if p > 0:
  597|                 entropy -= p * math.log2(p)
  598|         max_entropy = math.log2(max(len(cs.failure_modes), 2))
  599|         return round(entropy / max_entropy, 4) if max_entropy > 0 else 0.0
STUBS (callees outside this flow - signature + first docstring line only)
- replay.replay_memory_engine:ReplayMemoryEngine.query  src/replay/replay_memory_engine.py:183  `def query(self, feature_vector: list, cluster_id: int) -> dict:`  - Query memory for a cluster-conditioned intelligence summary.
TRIVIAL (omitted, <= 4 lines): ReplayMemoryEngine._failure_frequency, ReplayMemoryEngine._trap_frequency, ReplayMemoryEngine._transition_probability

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


============================== PACKET C-0123 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0123 (tier C) - root llm_research.evaluator:ResearchEvaluator.evaluate
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): ResearchEvaluator.evaluate -> _estimate_wins_in_filtered -> _filter_quality_score -> _best_mode -> save_evaluation [i] -> _print_summary
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### llm_research.evaluator:ResearchEvaluator.evaluate  (src/llm_research/evaluator.py:21-110)
   21|     def evaluate(report: ForwardTestReport, train_metrics: dict = None) -> dict:
   22|         """
   23|         Args:
   24|             report: ForwardTestReport from forward_tester
   25|             train_metrics: optional baseline metrics from training period (for overfitting check)
   26|         Returns:
   27|             evaluation dict with verdict and breakdown
   28|         """
   29|         baseline = report.baseline
   30|         hybrid = report.hybrid
   31|         policy = report.policy
   32| 
   33|         # ── Generalization ────────────────────────────────────────────────────
   34|         generalization = {
   35|             "hybrid_vs_baseline_pnl_delta": hybrid.total_pnl - baseline.total_pnl,
   36|             "hybrid_vs_baseline_winrate_delta": hybrid.win_rate - baseline.win_rate,
   37|             "hybrid_vs_baseline_trades_delta": hybrid.trades - baseline.trades,
   38|             "verdict": "GENERALIZES" if hybrid.total_pnl > baseline.total_pnl else "DOES_NOT_GENERALIZE",
   39|         }
   40| 
   41|         # ── Overfitting check ─────────────────────────────────────────────────
   42|         overfitting = {"verdict": "UNKNOWN"}
   43|         if train_metrics:
   44|             train_winrate = train_metrics.get("win_rate", 0.0)
   45|             fwd_winrate = hybrid.win_rate
   46|             winrate_drop = train_winrate - fwd_winrate
   47|             overfitting = {
   48|                 "train_win_rate": train_winrate,
   49|                 "forward_win_rate": fwd_winrate,
   50|                 "win_rate_drop": winrate_drop,
   51|                 "verdict": "OVERFIT" if winrate_drop > 0.10 else "CLEAN",
   52|                 "note": "Drop > 10pp = overfitting signal",
   53|             }
   54| 
   55|         # ── Contribution analysis ─────────────────────────────────────────────
   56|         engine_only_trades = baseline.trades - hybrid.trades
   57|         engine_only_wins = _estimate_wins_in_filtered(baseline, hybrid)
   58|         filter_quality = _filter_quality_score(baseline, hybrid, engine_only_trades, engine_only_wins)
   59| 
   60|         exploratory_trades = max(0, policy.trades - baseline.trades)
   61| 
   62|         contribution = {
   63|             "filter_contribution": {
   64|                 "trades_removed_by_policy": engine_only_trades,
   65|                 "estimated_bad_trades_removed": engine_only_wins,
   66|                 "filter_quality_score": filter_quality,
   67|                 "verdict": "POSITIVE" if filter_quality > 0.5 else "NEGATIVE",
   68|             },
   69|             "frequency_contribution": {
   70|                 "exploratory_trades_added": exploratory_trades,
   71|                 "tier1_trades": policy.tier1_trades,
   72|                 "tier2_trades": policy.tier2_trades,
   73|                 "verdict": "POSITIVE" if exploratory_trades > 0 and policy.total_pnl > 0 else "NEUTRAL",
   74|             },
   75|             "sizing_contribution": {
   76|                 "boosted_trades": hybrid.boosted_trades,
   77|                 "verdict": "ACTIVE" if hybrid.boosted_trades > 0 else "INACTIVE",
   78|             },
   79|         }
   80| 
   81|         # ── Overall verdict ───────────────────────────────────────────────────
   82|         keep_policy = (
   83|             generalization["verdict"] == "GENERALIZES"
   84|             and overfitting.get("verdict") != "OVERFIT"
   85|         )
   86| 
   87|         recommendation = {
   88|             "keep_policy": keep_policy,
   89|             "preferred_mode": _best_mode(baseline, policy, hybrid),
   90|             "next_step": (
   91|                 "Deploy hybrid mode to production shadow test"
   92|                 if keep_policy else
   93|                 "Discard policy — retrain with more data or different features"
   94|             ),
   95|         }
   96| 
   97|         return {
   98|             "summary": {
   99|                 "baseline_pnl": baseline.total_pnl,
  100|                 "policy_pnl": policy.total_pnl,
  101|                 "hybrid_pnl": hybrid.total_pnl,
  102|                 "baseline_trades": baseline.trades,
  103|                 "policy_trades": policy.trades,
  104|                 "hybrid_trades": hybrid.trades,
  105|             },
  106|             "generalization": generalization,
  107|             "overfitting": overfitting,
  108|             "contribution": contribution,
  109|             "recommendation": recommendation,
  110|         }

### llm_research.evaluator:_estimate_wins_in_filtered  (src/llm_research/evaluator.py:132-138)
  132| def _estimate_wins_in_filtered(baseline: ModeResult, hybrid: ModeResult) -> int:
  133|     """Rough estimate of bad trades removed (losers in filtered-out set)."""
  134|     removed = baseline.trades - hybrid.trades
  135|     if removed <= 0:
  136|         return 0
  137|     # assume filtered trades have baseline win rate (conservative estimate)
  138|     return int(removed * baseline.win_rate)

### llm_research.evaluator:_filter_quality_score  (src/llm_research/evaluator.py:121-129)
  121| def _filter_quality_score(baseline: ModeResult, hybrid: ModeResult,
  122|                            removed: int, removed_wins: int) -> float:
  123|     """Score 0–1: 1.0 = only losers removed, 0.0 = only winners removed."""
  124|     if removed == 0:
  125|         return 1.0
  126|     # If hybrid win_rate > baseline win_rate, filter is removing losers
  127|     if hybrid.win_rate >= baseline.win_rate:
  128|         return 1.0
  129|     return max(0.0, hybrid.win_rate / max(baseline.win_rate, 0.01))

### llm_research.evaluator:_best_mode  (src/llm_research/evaluator.py:141-148)
  141| def _best_mode(baseline: ModeResult, policy: ModeResult, hybrid: ModeResult) -> str:
  142|     best = max(
  143|         [("BASELINE", baseline.total_pnl),
  144|          ("POLICY", policy.total_pnl),
  145|          ("HYBRID", hybrid.total_pnl)],
  146|         key=lambda x: x[1]
  147|     )
  148|     return best[0]

### llm_research.evaluator:save_evaluation  (src/llm_research/evaluator.py:113-118)
  113| def save_evaluation(evaluation: dict, path: str = "results/llm_research/evaluation.json"):
  114|     Path(path).parent.mkdir(parents=True, exist_ok=True)
  115|     with open(path, "w") as f:
  116|         json.dump(evaluation, f, indent=2)
  117|     log.info("Evaluation saved: %s", path)
  118|     _print_summary(evaluation)

### llm_research.evaluator:_print_summary  (src/llm_research/evaluator.py:151-161)
  151| def _print_summary(evaluation: dict):
  152|     s = evaluation.get("summary", {})
  153|     rec = evaluation.get("recommendation", {})
  154|     log.info("=" * 60)
  155|     log.info("FORWARD TEST EVALUATION SUMMARY")
  156|     log.info("  Baseline: trades=%d pnl=%.0f", s.get("baseline_trades", 0), s.get("baseline_pnl", 0))
  157|     log.info("  Policy:   trades=%d pnl=%.0f", s.get("policy_trades", 0), s.get("policy_pnl", 0))
  158|     log.info("  Hybrid:   trades=%d pnl=%.0f", s.get("hybrid_trades", 0), s.get("hybrid_pnl", 0))
  159|     log.info("  Verdict: keep_policy=%s preferred=%s", rec.get("keep_policy"), rec.get("preferred_mode"))
  160|     log.info("  Next: %s", rec.get("next_step"))
  161|     log.info("=" * 60)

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


============================== PACKET C-0124 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0124 (tier C) - root llm_research.forward_tester:ModeResult.win_rate
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): ModeResult.win_rate -> ModeResult.expectancy [i] -> ModeResult.profit_density [i] -> ForwardTestReport.to_dict [i] -> ForwardTestReport._analyze -> save_report [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### llm_research.forward_tester:ForwardTestReport.to_dict  (src/llm_research/forward_tester.py:53-64)
   53|     def to_dict(self) -> dict:
   54|         return {
   55|             "forward_rows": self.forward_rows,
   56|             "train_rows": self.train_rows,
   57|             "policy_source": self.policy_source,
   58|             "modes": {
   59|                 "BASELINE": self.baseline.__dict__,
   60|                 "POLICY": self.policy.__dict__,
   61|                 "HYBRID": self.hybrid.__dict__,
   62|             },
   63|             "analysis": self._analyze(),
   64|         }

### llm_research.forward_tester:ForwardTestReport._analyze  (src/llm_research/forward_tester.py:66-83)
   66|     def _analyze(self) -> dict:
   67|         """Generalization + overfitting + contribution analysis."""
   68|         return {
   69|             "llm_improves_winrate": self.hybrid.win_rate > self.baseline.win_rate,
   70|             "llm_improves_pnl": self.hybrid.total_pnl > self.baseline.total_pnl,
   71|             "llm_adds_trades": self.policy.trades > self.baseline.trades,
   72|             "hybrid_best_pnl": max(
   73|                 self.baseline.total_pnl, self.policy.total_pnl, self.hybrid.total_pnl
   74|             ) == self.hybrid.total_pnl,
   75|             "filter_quality": {
   76|                 "engine_buys_llm_blocks": self.baseline.trades - self.hybrid.trades,
   77|                 "description": "Trades engine accepted but hybrid filtered (policy veto)"
   78|             },
   79|             "missed_opportunity": {
   80|                 "llm_adds_engine_skips": max(0, self.policy.trades - self.baseline.trades),
   81|                 "description": "Trades LLM took that engine skipped (exploratory)"
   82|             },
   83|         }
TRIVIAL (omitted, <= 4 lines): ModeResult.win_rate, ModeResult.expectancy, ModeResult.profit_density, save_report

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

