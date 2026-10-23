
============================== PACKET C-0089 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0089 (tier C) - root control_plane.server:ControlPlaneServer.start
- Intended behaviour (spec):
  [control_plane] (authority: docs/reference/control-plane.md; CLAUDE.md 3.3, 4 (localhost-only, no auth/TLS))
  - Internal control plane that orchestrates EXISTING CLI workflows without changing engine internals. Localhost-only, no auth/TLS.
  - registry.py is the single source of truth for command metadata (args schema, category, tutorial stage, artifact patterns); jobs.py is a threaded subprocess executor with persisted run records, log capture and artifact discovery.
  [control_plane.dashboard_api] (authority: src/control_plane/dashboard_api.py module docstring)
  - Read-only data API for the Trading Dashboard: reads straight from disk files, no src.* imports (avoids import-time side effects), stateless and thread-safe.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): TradingDashboardAPI._tradenet_version -> TradingDashboardAPI.models_payload [i] -> TradingDashboardAPI.zone_gate_models_payload [i] -> TradingDashboardAPI.rr_models_payload [i] -> TradingDashboardAPI.tradenet_models_payload [i] -> TradingDashboardAPI.instruments_payload [i] -> _instruments_from_disk -> TradingDashboardAPI.opportunities_payload [i]
- Called from: control_plane.dashboard_api:TradingDashboardAPI.model_versions_payload, control_plane.server:create_handler
KNOWN (already recorded - do NOT re-report these):
- F-038: In the gate-ON fusion the "RR" engine is a GAUSSIAN DUPLICATE — rr_fusion degrades to gaussian on ~all candidate bars [FIX SHIPPED — rr_fusi

CODE (only these functions are under review; STUBS are context only)
### control_plane.dashboard_api:TradingDashboardAPI._tradenet_version  (src/control_plane/dashboard_api.py:462-496)
  462|     def _tradenet_version(self) -> dict[str, Any]:
  463|         # ── Try new versioned registry first ─────────────────────────────────
  464|         reg = _read_json(MODELS_DIR / "tradenet_registry.json")
  465|         if reg and isinstance(reg, dict):
  466|             active_entry = next(
  467|                 (v for v in reg.values() if isinstance(v, dict) and v.get("active")),
  468|                 None,
  469|             )
  470|             if active_entry:
  471|                 mf_path = REPO_ROOT / active_entry.get("model_file", "")
  472|                 return {
  473|                     "version":        active_entry["version"],
  474|                     "model_file":     active_entry.get("model_file", ""),
  475|                     "trained_at":     (active_entry.get("trained_at") or "")[:10],
  476|                     "metrics":        active_entry.get("metrics", {}),
  477|                     "total_versions": len(reg),
  478|                     "status":         "ok" if mf_path.exists() else "file-missing",
  479|                 }
  480|             return {"status": "no-active", "total_versions": len(reg)}
  481| 
  482|         # ── Fallback: glob .pth files (pre-registry) ─────────────────────────
  483|         pth_files = sorted(MODELS_DIR.glob("tradenet_p5_*.pth"))
  484|         if not pth_files:
  485|             return {"file": None, "version": None, "trained_at": None,
  486|                     "count": 0, "total_versions": 0, "status": "no-files"}
  487|         latest = pth_files[-1]
  488|         mtime  = datetime.fromtimestamp(latest.stat().st_mtime, tz=timezone.utc).strftime("%Y-%m-%d")
  489|         return {
  490|             "file":           latest.name,
  491|             "version":        latest.stem.replace("tradenet_p5_", ""),
  492|             "trained_at":     mtime,
  493|             "count":          len(pth_files),
  494|             "total_versions": len(pth_files),
  495|             "status":         "ok",
  496|         }

### control_plane.dashboard_api:TradingDashboardAPI.models_payload  (src/control_plane/dashboard_api.py:281-314)
  281|     def models_payload(self) -> dict[str, Any]:
  282|         """
  283|         Returns all Gaussian model versions from the registry, sorted by
  284|         trained_at descending (entries with no trained_at sort last).
  285|         """
  286|         try:
  287|             reg = json.loads(GAUSSIAN_REGISTRY.read_text(encoding="utf-8"))
  288|         except FileNotFoundError:
  289|             return {"models": [], "error": "registry not found"}
  290|         except Exception as exc:
  291|             return {"models": [], "error": str(exc)}
  292| 
  293|         models = []
  294|         for key, entry in reg.items():
  295|             if key.startswith("_") or not isinstance(entry, dict):
  296|                 continue
  297|             m = entry.get("metrics") or {}
  298|             models.append({
  299|                 "version":            entry.get("version", key),
  300|                 "active":             bool(entry.get("active", False)),
  301|                 "corr_expected_rr":   m.get("corr_expected_rr"),
  302|                 "calibration_error":  m.get("calibration_error"),
  303|                 "n_train":            m.get("n_train"),
  304|                 "trained_at":         entry.get("trained_at"),
  305|                 "run_id":             entry.get("run_id"),
  306|                 "instrument":         entry.get("instrument"),
  307|             })
  308| 
  309|         # Sort by trained_at descending; None sorts last
  310|         def _sort_key(e: dict) -> str:
  311|             return e["trained_at"] or "0000"
  312| 
  313|         models.sort(key=_sort_key, reverse=True)
  314|         return {"models": models}

### control_plane.dashboard_api:TradingDashboardAPI.zone_gate_models_payload  (src/control_plane/dashboard_api.py:558-579)
  558|     def zone_gate_models_payload(self) -> dict[str, Any]:
  559|         reg = _read_json(MODELS_DIR / "zone_gate_registry.json")
  560|         if not reg:
  561|             return {"models": [], "error": "zone_gate_registry.json not found"}
  562|         models = []
  563|         for key, entry in reg.items():
  564|             if not isinstance(entry, dict):
  565|                 continue
  566|             mf = entry.get("model_file", "")
  567|             models.append({
  568|                 "version":              entry.get("version", key),
  569|                 "active":               bool(entry.get("active", False)),
  570|                 "n_zones":              entry.get("n_zones", 0),
  571|                 "n_clusters_requested": entry.get("n_clusters_requested", 0),
  572|                 "trained_at":           (entry.get("trained_at") or "")[:10],
  573|                 "model_file":           mf,
  574|                 "file_exists":          (REPO_ROOT / mf).exists() if mf else False,
  575|                 "run_id":               entry.get("run_id"),
  576|                 "instrument":           entry.get("instrument"),
  577|             })
  578|         models.sort(key=lambda x: x.get("trained_at") or "0000", reverse=True)
  579|         return {"models": models}

### control_plane.dashboard_api:TradingDashboardAPI.rr_models_payload  (src/control_plane/dashboard_api.py:581-604)
  581|     def rr_models_payload(self) -> dict[str, Any]:
  582|         reg = _read_json(MODELS_DIR / "rr_registry.json")
  583|         if not reg:
  584|             return {"models": [], "error": "rr_registry.json not found"}
  585|         models = []
  586|         for key, entry in reg.items():
  587|             if not isinstance(entry, dict):
  588|                 continue
  589|             m = entry.get("metrics") or {}
  590|             models.append({
  591|                 "version":      entry.get("version", key),
  592|                 "active":       bool(entry.get("active", False)),
  593|                 "n_samples":    entry.get("n_samples"),
  594|                 "n_features":   entry.get("n_features", 35),
  595|                 "ridge_alpha":  m.get("ridge_alpha"),
  596|                 "model_file":   entry.get("model_file"),
  597|                 "model_exists": bool(entry.get("model_exists", False)),
  598|                 "dataset_file": entry.get("dataset_file"),
  599|                 "trained_at":   (entry.get("trained_at") or "")[:10],
  600|                 "run_id":       entry.get("run_id"),
  601|                 "instrument":   entry.get("instrument"),
  602|             })
  603|         models.sort(key=lambda x: x.get("trained_at") or "0000", reverse=True)
  604|         return {"models": models}

### control_plane.dashboard_api:TradingDashboardAPI.tradenet_models_payload  (src/control_plane/dashboard_api.py:606-627)
  606|     def tradenet_models_payload(self) -> dict[str, Any]:
  607|         reg = _read_json(MODELS_DIR / "tradenet_registry.json")
  608|         if not reg:
  609|             return {"models": [], "error": "tradenet_registry.json not found"}
  610|         models = []
  611|         for key, entry in reg.items():
  612|             if not isinstance(entry, dict):
  613|                 continue
  614|             mf = entry.get("model_file", "")
  615|             mf_path = REPO_ROOT / mf if mf else None
  616|             models.append({
  617|                 "version":    entry.get("version", key),
  618|                 "active":     bool(entry.get("active", False)),
  619|                 "model_file": mf,
  620|                 "trained_at": (entry.get("trained_at") or "")[:10],
  621|                 "metrics":    entry.get("metrics", {}),
  622|                 "file_exists": mf_path.exists() if mf_path else False,
  623|                 "run_id":     entry.get("run_id"),
  624|                 "instrument": entry.get("instrument"),
  625|             })
  626|         models.sort(key=lambda x: x.get("trained_at") or "0000", reverse=True)
  627|         return {"models": models}

### control_plane.dashboard_api:TradingDashboardAPI.instruments_payload  (src/control_plane/dashboard_api.py:1237-1285)
 1237|     def instruments_payload(self) -> dict[str, Any]:
 1238|         """
 1239|         Return instruments sourced from the active production config PLUS any
 1240|         instrument that has produced a run / logs / parquet / market symbol map
 1241|         entry on disk.
 1242| 
 1243|         Combines: data_ingestion.pairs (forex) + inout.scanner.allowed_symbols
 1244|         (crypto) + market_router.symbol_map keys + instruments with a
 1245|         results/run_*_<INSTR>/, logs/<INSTR>/, or data/*_M15.* presence.
 1246| 
 1247|         Why on-disk discovery: the active production config is authorative for
 1248|         config *parameters* but is NOT the complete set of tradable symbols.
 1249|         XAUUSD, for example, has backtest runs under results/run_*_XAUUSD and a
 1250|         market-router FOREX entry, yet is absent from the active config's
 1251|         `pairs` / `allowed_symbols` — so a config-only union hides it from the
 1252|         instrument dropdown.
 1253|         """
 1254|         names: set[str] = set()
 1255|         try:
 1256|             active_ver = ACTIVE_VERSION_FILE.read_text(encoding="utf-8").strip()
 1257|         except Exception:
 1258|             active_ver = None
 1259|         if active_ver:
 1260|             cfg = _read_json(PROD_CONFIG_DIR / f"{active_ver}.json")
 1261|             if not isinstance(cfg, dict):
 1262|                 raise ConfigKeyMissingError(
 1263|                     ["active_config"], section="<root>", consumer="dashboard_api",
 1264|                 )
 1265|             ingested = require_section(cfg, "data_ingestion", consumer="dashboard_api")
 1266|             names |= set(require(
 1267|                 ingested, "pairs", section_name="data_ingestion", consumer="dashboard_api",
 1268|             ))
 1269|             inout = require_section(cfg, "inout", consumer="dashboard_api")
 1270|             scanner = require_section(inout, "scanner", consumer="dashboard_api")
 1271|             names |= set(require(
 1272|                 scanner, "allowed_symbols",
 1273|                 section_name="inout.scanner", consumer="dashboard_api",
 1274|             ))
 1275|             router = require_section(cfg, "market_router", consumer="dashboard_api")
 1276|             names |= set(require(
 1277|                 router, "symbol_map",
 1278|                 section_name="market_router", consumer="dashboard_api",
 1279|             ))
 1280|         names |= _instruments_from_disk()
 1281|         names |= set(KNOWN_INSTRUMENTS)
 1282|         if names:
 1283|             return {"instruments": sorted(names)}
 1284|         # Fallback: return first two known instruments
 1285|         return {"instruments": KNOWN_INSTRUMENTS[:2]}

### control_plane.dashboard_api:_instruments_from_disk  (src/control_plane/dashboard_api.py:104-143)
  104| def _instruments_from_disk() -> set[str]:
  105|     """Discover instrument names from on-disk artifacts (backtest runs, logs dirs, M15 data).
  106| 
  107|     Doesn't require the active config to know about a symbol — an instrument
  108|     becomes selectable as soon as it has produced any of:
  109|       * results/run_*_<INSTR>/           (backtest run)
  110|       * logs/<INSTR>/                     (scanner run / opportunities)
  111|       * data/<INSTR>_M15.<csv|parquet>    (ingested market data)
  112|     """
  113|     names: set[str] = set()
  114| 
  115|     # results/run_<ts>_<INSTR>/  -> suffix after last '_'.
  116|     for d in RESULTS_DIR.glob("run_*"):
  117|         if d.is_dir():
  118|             parts = d.name.split("_")
  119|             if len(parts) >= 3:  # run_YYYYMMDD_HHMMSS_<INSTR>
  120|                 names.add(parts[-1])
  121| 
  122|     def _is_symbol(n: str) -> bool:
  123|         # Symbols are uppercase alphanumerics ending in a quote currency
  124|         # (EURUSD, XAUUSD, BTCUSDT, ...). This excludes run-timeframe tails
  125|         # ("M15" from run_*_BNBUSDT_M15) and non-instrument dirs ("AGENT").
  126|         return bool(n) and n.isalnum() and n.isupper() and (
  127|             n in KNOWN_INSTRUMENTS or n.endswith(("USDT", "USD", "EUR", "GBP",
  128|                                                    "JPY", "CHF", "CAD", "AUD", "NZD"))
  129|         )
  130| 
  131|     # logs/<INSTR>/ top-level dirs — keep only plausible symbol names.
  132|     for d in LOGS_DIR.glob("*"):
  133|         if d.is_dir() and _is_symbol(d.name):
  134|             names.add(d.name)
  135| 
  136|     # data/<INSTR>_M15.<csv|parquet>
  137|     data_dir = REPO_ROOT / "data"
  138|     for f in data_dir.glob("*_M15.*"):
  139|         stem = f.stem
  140|         if stem.endswith("_M15"):
  141|             names.add(stem[:-4])
  142| 
  143|     return {n for n in names if _is_symbol(n)}

### control_plane.dashboard_api:TradingDashboardAPI.opportunities_payload  (src/control_plane/dashboard_api.py:640-714)
  640|     def opportunities_payload(
  641|         self,
  642|         instrument: str = "EURUSD",
  643|         page: int = 1,
  644|         per_page: int = 20,
  645|         direction: str = "",
  646|         outcome: str = "",
  647|     ) -> dict[str, Any]:
  648|         """
  649|         Stream-paginated read of opportunities_{instrument}.jsonl.
  650|         Never loads the full file (289 MB for EURUSD).
  651|         Features dict is excluded from response records.
  652|         """
  653|         path = self._find_opportunity_file(instrument)
  654|         empty = {
  655|             "records": [], "page": page, "per_page": per_page,
  656|             "total_count_estimate": 0, "has_more": False, "count_is_estimate": True,
  657|         }
  658|         if path is None:
  659|             return empty
  660| 
  661|         filtered = bool(direction or outcome)
  662|         total_estimate = _estimate_line_count(path)
  663|         skip = (page - 1) * per_page
  664| 
  665|         records: list[dict] = []
  666|         matched = 0
  667|         extra = False  # did we see a record beyond per_page (for has_more)?
  668| 
  669|         try:
  670|             with open(path, "r", encoding="utf-8", errors="replace") as f:
  671|                 for raw_line in f:
  672|                     raw_line = raw_line.strip()
  673|                     if not raw_line:
  674|                         continue
  675|                     try:
  676|                         rec = json.loads(raw_line)
  677|                     except json.JSONDecodeError:
  678|                         continue
  679| 
  680|                     # Apply filters
  681|                     if direction and rec.get("direction") != direction:
  682|                         continue
  683|                     if outcome and rec.get("outcome") != outcome:
  684|                         continue
  685| 
  686|                     matched += 1
  687|                     if matched <= skip:
  688|                         continue
  689|                     if len(records) >= per_page:
  690|                         extra = True
  691|                         break
  692| 
  693|                     # Omit features to keep response lean
  694|                     records.append({
  695|                         "timestamp":        rec.get("timestamp"),
  696|                         "instrument":       rec.get("instrument"),
  697|                         "direction":        rec.get("direction"),
  698|                         "outcome":          rec.get("outcome"),
  699|                         "rr_achieved":      rec.get("rr_achieved"),
  700|                         "duration_candles": rec.get("duration_candles"),
  701|                         "mfe":              rec.get("mfe"),
  702|                         "mae":              rec.get("mae"),
  703|                     })
  704|         except Exception as exc:
  705|             return {**empty, "error": str(exc)}
  706| 
  707|         return {
  708|             "records":              records,
  709|             "page":                 page,
  710|             "per_page":             per_page,
  711|             "total_count_estimate": total_estimate,
  712|             "has_more":             extra,
  713|             "count_is_estimate":    True,
  714|         }
STUBS (callees outside this flow - signature + first docstring line only)
- control_plane.dashboard_api:_read_json  src/control_plane/dashboard_api.py:38  `def _read_json(path: Path) -> dict | list | None:`  - Read and parse a JSON file. Returns None on any error.
- config_layer.strict_config:ConfigKeyMissingError.__init__  src/config_layer/strict_config.py:45  `def __init__(`
- config_layer.strict_config:require_section  src/config_layer/strict_config.py:130  `def require_section(`  - Return the nested section ``cfg[name]``; absent or non-mapping fails closed.
- config_layer.strict_config:require  src/config_layer/strict_config.py:90  `def require(`  - Return ``section[key]``; raise ``ConfigKeyMissingError`` if the key is absent.
- control_plane.dashboard_api:TradingDashboardAPI._find_opportunity_file  src/control_plane/dashboard_api.py:718  `def _find_opportunity_file(self, instrument: str) -> "Path | None":`  - Resolve the latest opportunities JSONL for an instrument.
- control_plane.dashboard_api:_estimate_line_count  src/control_plane/dashboard_api.py:161  `def _estimate_line_count(path: Path, sample_lines: int = 20) -> int:`  - O(sample_lines) line-count estimate from file size + average line length.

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


============================== PACKET C-0090 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0090 (tier C) - root control_plane.server:ControlPlaneServer.start
- Intended behaviour (spec):
  [control_plane] (authority: docs/reference/control-plane.md; CLAUDE.md 3.3, 4 (localhost-only, no auth/TLS))
  - Internal control plane that orchestrates EXISTING CLI workflows without changing engine internals. Localhost-only, no auth/TLS.
  - registry.py is the single source of truth for command metadata (args schema, category, tutorial stage, artifact patterns); jobs.py is a threaded subprocess executor with persisted run records, log capture and artifact discovery.
  [control_plane.dashboard_api] (authority: src/control_plane/dashboard_api.py module docstring)
  - Read-only data API for the Trading Dashboard: reads straight from disk files, no src.* imports (avoids import-time side effects), stateless and thread-safe.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): TradingDashboardAPI._find_opportunity_file -> _estimate_line_count -> TradingDashboardAPI.opportunity_stats_payload [i] -> TradingDashboardAPI.scan_jobs_payload [i] -> TradingDashboardAPI.opportunity_analytics_payload [i] -> TradingDashboardAPI.trades_payload [i] -> _safe_float -> _volatility_regime_label
- Called from: control_plane.dashboard_api:TradingDashboardAPI.equity_curve_payload, control_plane.dashboard_api:TradingDashboardAPI.executive_payload, control_plane.dashboard_api:TradingDashboardAPI.opportunities_payload, control_plane.server:create_handler
KNOWN (already recorded - do NOT re-report these):
- F-038: In the gate-ON fusion the "RR" engine is a GAUSSIAN DUPLICATE — rr_fusion degrades to gaussian on ~all candidate bars [FIX SHIPPED — rr_fusi

CODE (only these functions are under review; STUBS are context only)
### control_plane.dashboard_api:TradingDashboardAPI._find_opportunity_file  (src/control_plane/dashboard_api.py:718-738)
  718|     def _find_opportunity_file(self, instrument: str) -> "Path | None":
  719|         """Resolve the latest opportunities JSONL for an instrument.
  720| 
  721|         Priority:
  722|           1. logs/{instrument}/{latest_run_dir}/opportunities.jsonl  (scanner output)
  723|           2. logs/opportunities_{instrument}.jsonl                   (legacy flat file)
  724|         Returns None if neither exists.
  725|         """
  726|         run_dir = LOGS_DIR / instrument
  727|         if run_dir.is_dir():
  728|             runs = sorted(
  729|                 (d for d in run_dir.iterdir() if d.is_dir()),
  730|                 key=lambda d: d.name,
  731|                 reverse=True,
  732|             )
  733|             for run in runs:
  734|                 candidate = run / "opportunities.jsonl"
  735|                 if candidate.exists():
  736|                     return candidate
  737|         flat = LOGS_DIR / f"opportunities_{instrument}.jsonl"
  738|         return flat if flat.exists() else None

### control_plane.dashboard_api:_estimate_line_count  (src/control_plane/dashboard_api.py:161-180)
  161| def _estimate_line_count(path: Path, sample_lines: int = 20) -> int:
  162|     """O(sample_lines) line-count estimate from file size + average line length."""
  163|     try:
  164|         file_size = path.stat().st_size
  165|         if file_size == 0:
  166|             return 0
  167|         sample_bytes = 0
  168|         n = 0
  169|         with open(path, "r", encoding="utf-8", errors="replace") as f:
  170|             for line in f:
  171|                 sample_bytes += len(line.encode("utf-8", errors="replace"))
  172|                 n += 1
  173|                 if n >= sample_lines:
  174|                     break
  175|         if n == 0:
  176|             return 0
  177|         avg = sample_bytes / n
  178|         return int(file_size / avg) if avg > 0 else 0
  179|     except Exception:
  180|         return 0

### control_plane.dashboard_api:TradingDashboardAPI.opportunity_stats_payload  (src/control_plane/dashboard_api.py:742-825)
  742|     def opportunity_stats_payload(self, instrument: str = "EURUSD") -> dict[str, Any]:
  743|         """
  744|         Aggregate win rates from the first 10,000 records of the opportunity log.
  745|         Win = rr_achieved > 0.
  746|         Session comes from record['features']['session'] (float like 1.0, 2.0, 3.0).
  747|         Also returns avg_rr across the sampled window.
  748|         """
  749|         path = self._find_opportunity_file(instrument)
  750|         empty = {
  751|             "win_rate_by_direction": {},
  752|             "win_rate_by_session":   {},
  753|             "outcome_distribution":  {},
  754|             "total_sampled":         0,
  755|             "avg_rr":                None,
  756|         }
  757|         if path is None:
  758|             return empty
  759| 
  760|         dir_wins: dict[str, int] = {}
  761|         dir_total: dict[str, int] = {}
  762|         sess_wins: dict[str, int] = {}
  763|         sess_total: dict[str, int] = {}
  764|         outcome_counts: dict[str, int] = {}
  765|         rr_sum:   float = 0.0
  766|         rr_count: int   = 0
  767|         n = 0
  768| 
  769|         try:
  770|             with open(path, "r", encoding="utf-8", errors="replace") as f:
  771|                 for raw_line in f:
  772|                     if n >= 10_000:
  773|                         break
  774|                     raw_line = raw_line.strip()
  775|                     if not raw_line:
  776|                         continue
  777|                     try:
  778|                         rec = json.loads(raw_line)
  779|                     except json.JSONDecodeError:
  780|                         continue
  781|                     if rec.get("type") == "run_header":
  782|                         continue
  783| 
  784|                     n += 1
  785|                     d   = rec.get("direction", "unknown")
  786|                     rr  = float(rec.get("rr_achieved", 0.0) or 0.0)
  787|                     win = rr > 0
  788|                     oc  = rec.get("outcome", "UNKNOWN")
  789| 
  790|                     # avg_rr accumulator
  791|                     rr_sum   += rr
  792|                     rr_count += 1
  793| 
  794|                     # Direction win rate
  795|                     dir_total[d] = dir_total.get(d, 0) + 1
  796|                     if win:
  797|                         dir_wins[d] = dir_wins.get(d, 0) + 1
  798| 
  799|                     # Session win rate (from nested features)
  800|                     feats = rec.get("features") or {}
  801|                     sess_raw = feats.get("session")
  802|                     if sess_raw is not None:
  803|                         sess_key = str(float(sess_raw))
  804|                         sess_total[sess_key] = sess_total.get(sess_key, 0) + 1
  805|                         if win:
  806|                             sess_wins[sess_key] = sess_wins.get(sess_key, 0) + 1
  807| 
  808|                     # Outcome distribution
  809|                     outcome_counts[oc] = outcome_counts.get(oc, 0) + 1
  810| 
  811|         except Exception:
  812|             pass
  813| 
  814|         wr_dir  = {d: round(dir_wins.get(d, 0) / dir_total[d], 4)
  815|                    for d in dir_total if dir_total[d] > 0}
  816|         wr_sess = {s: round(sess_wins.get(s, 0) / sess_total[s], 4)
  817|                    for s in sess_total if sess_total[s] > 0}
  818| 
  819|         return {
  820|             "win_rate_by_direction": wr_dir,
  821|             "win_rate_by_session":   wr_sess,
  822|             "outcome_distribution":  outcome_counts,
  823|             "total_sampled":         n,
  824|             "avg_rr":                round(rr_sum / rr_count, 4) if rr_count else None,
  825|         }

### control_plane.dashboard_api:TradingDashboardAPI.scan_jobs_payload  (src/control_plane/dashboard_api.py:827-858)
  827|     def scan_jobs_payload(self, instrument: str = "EURUSD") -> dict[str, Any]:
  828|         """List completed opportunity scanner runs for an instrument (latest 20)."""
  829|         run_dir = LOGS_DIR / instrument
  830|         if not run_dir.is_dir():
  831|             return {"jobs": []}
  832|         jobs: list[dict] = []
  833|         for d in sorted(run_dir.iterdir(), key=lambda d: d.name, reverse=True):
  834|             if not d.is_dir():
  835|                 continue
  836|             opp_file = d / "opportunities.jsonl"
  837|             if not opp_file.exists():
  838|                 continue
  839|             run_id   = d.name          # "YYYYMMDD_HHMMSS"
  840|             job_time = run_id
  841|             rec_est  = _estimate_line_count(opp_file)
  842|             # Try to read run_header for richer metadata
  843|             try:
  844|                 with open(opp_file, "r", encoding="utf-8", errors="replace") as f:
  845|                     first_line = f.readline().strip()
  846|                 hdr = json.loads(first_line) if first_line else {}
  847|                 if hdr.get("type") == "run_header":
  848|                     job_time = hdr.get("started_at", run_id)[:16].replace("T", " ")
  849|             except Exception:
  850|                 pass
  851|             jobs.append({
  852|                 "id":     f"SCAN-{run_id}",
  853|                 "inst":   instrument,
  854|                 "time":   job_time,
  855|                 "rec":    f"{max(0, rec_est - 1):,}",   # subtract header line
  856|                 "status": "Completed",
  857|             })
  858|         return {"jobs": jobs[:20]}

### control_plane.dashboard_api:TradingDashboardAPI.opportunity_analytics_payload  (src/control_plane/dashboard_api.py:860-939)
  860|     def opportunity_analytics_payload(self, instrument: str = "EURUSD") -> dict[str, Any]:
  861|         """Stride-sampled analytics for scatter + time-series charts.
  862| 
  863|         Reads up to ~2,000 records uniformly across the file (stride-based).
  864|         Returns:
  865|           scatter_points     — list of {x, y, color} (max 300)
  866|           outcomes_over_time — list of {period, tp, sl, to} bucketed by quarter
  867|         """
  868|         path = self._find_opportunity_file(instrument)
  869|         empty: dict[str, Any] = {"scatter_points": [], "outcomes_over_time": []}
  870|         if path is None:
  871|             return empty
  872| 
  873|         total_lines = _estimate_line_count(path)
  874|         stride      = max(1, total_lines // 2_000)
  875|         OUTCOME_COLOR = {
  876|             "TP_HIT":  "#22c55e",
  877|             "SL_HIT":  "#ef4444",
  878|             "TIMEOUT": "#facc15",
  879|         }
  880|         scatter: list[dict] = []
  881|         buckets: dict[str, dict] = {}
  882| 
  883|         try:
  884|             with open(path, "r", encoding="utf-8", errors="replace") as f:
  885|                 for i, raw_line in enumerate(f):
  886|                     if i % stride != 0:
  887|                         continue
  888|                     raw_line = raw_line.strip()
  889|                     if not raw_line:
  890|                         continue
  891|                     try:
  892|                         rec = json.loads(raw_line)
  893|                     except json.JSONDecodeError:
  894|                         continue
  895|                     if rec.get("type") == "run_header":
  896|                         continue
  897| 
  898|                     outcome = rec.get("outcome", "UNKNOWN")
  899|                     feats   = rec.get("features") or {}
  900|                     rr      = float(rec.get("rr_achieved", 0) or 0)
  901| 
  902|                     # Scatter: rsi_14 as x-axis, rr_achieved mapped to 0–100 as y-axis
  903|                     rsi = float(feats.get("rsi_14", 50) or 50)
  904|                     y   = min(100.0, max(0.0, (rr + 1) * 50.0))
  905|                     scatter.append({
  906|                         "x":     round(rsi, 1),
  907|                         "y":     round(y, 1),
  908|                         "color": OUTCOME_COLOR.get(outcome, "#7f8da6"),
  909|                     })
  910| 
  911|                     # Time-series: bucket by quarter
  912|                     ts = rec.get("timestamp", "")
  913|                     if ts and len(ts) >= 7:
  914|                         try:
  915|                             yr  = int(ts[:4])
  916|                             mo  = int(ts[5:7])
  917|                             qtr = (mo - 1) // 3 + 1
  918|                             key = f"{yr}-Q{qtr}"
  919|                             if key not in buckets:
  920|                                 buckets[key] = {"tp": 0, "sl": 0, "to": 0}
  921|                             if outcome == "TP_HIT":
  922|                                 buckets[key]["tp"] += 1
  923|                             elif outcome == "SL_HIT":
  924|                                 buckets[key]["sl"] += 1
  925|                             elif outcome == "TIMEOUT":
  926|                                 buckets[key]["to"] += 1
  927|                         except ValueError:
  928|                             pass
  929|         except Exception:
  930|             return empty
  931| 
  932|         outcomes_over_time = [
  933|             {"period": k, **v}
  934|             for k, v in sorted(buckets.items())
  935|         ]
  936|         return {
  937|             "scatter_points":     scatter[:300],
  938|             "outcomes_over_time": outcomes_over_time,
  939|         }

### control_plane.dashboard_api:TradingDashboardAPI.trades_payload  (src/control_plane/dashboard_api.py:943-993)
  943|     def trades_payload(
  944|         self,
  945|         instrument: str = "EURUSD",
  946|         page: int = 1,
  947|         per_page: int = 50,
  948|         run_id: str | None = None,
  949|     ) -> dict[str, Any]:
  950|         """
  951|         Paginated trade journal from a run's INSTRUMENT_trades.csv.
  952|         ``run_id`` selects a specific backtest run; when omitted the latest run
  953|         is used (backward compatible).
  954|         """
  955|         empty = {"records": [], "page": page, "per_page": per_page, "total_count": 0}
  956|         run = _resolve_run(instrument, run_id)
  957|         if run is None or not run.trades_path.exists():
  958|             return {**empty, "run_id": run_id, "error": "run not found"}
  959|         csv_path = run.trades_path
  960| 
  961|         rows: list[dict] = []
  962|         try:
  963|             with open(csv_path, newline="", encoding="utf-8") as f:
  964|                 reader = csv.DictReader(f)
  965|                 for row in reader:
  966|                     try:
  967|                         rows.append({
  968|                             "trade_id":     row.get("trade_id", ""),
  969|                             "opened_at":    row.get("opened_at", ""),
  970|                             "direction":    row.get("direction", ""),
  971|                             "pnl_rr_net":   _safe_float(row.get("pnl_rr_net")),
  972|                             "exit_reason":  row.get("exit_reason", ""),
  973|                             "session":      row.get("session", ""),
  974|                             "capital_after": _safe_float(row.get("capital_after")),
  975|                             "risk_score":   _safe_float(row.get("risk_score")),
  976|                             "volatility_regime_label": _volatility_regime_label(row.get("volatility_regime")),
  977|                         })
  978|                     except Exception:
  979|                         continue
  980|         except Exception as exc:
  981|             return {**empty, "error": str(exc)}
  982| 
  983|         total = len(rows)
  984|         start = (page - 1) * per_page
  985|         page_rows = rows[start: start + per_page]
  986| 
  987|         return {
  988|             "records":     page_rows,
  989|             "page":        page,
  990|             "per_page":    per_page,
  991|             "total_count": total,
  992|             "run_id":      run.run_id,
  993|         }

### control_plane.dashboard_api:_safe_float  (src/control_plane/dashboard_api.py:1407-1414)
 1407| def _safe_float(value: Any, default: float | None = None) -> float | None:
 1408|     """Cast value to float, return default on failure."""
 1409|     if value is None or value == "":
 1410|         return default
 1411|     try:
 1412|         return float(value)
 1413|     except (TypeError, ValueError):
 1414|         return default

### control_plane.dashboard_api:_volatility_regime_label  (src/control_plane/dashboard_api.py:1396-1404)
 1396| def _volatility_regime_label(value: Any) -> str | None:
 1397|     """Map a trade's volatility_regime ordinal (0/1/2, possibly float-stringed
 1398|     like session) to 'LOW'/'NORMAL'/'HIGH'. None/unrecognized -> None."""
 1399|     if value is None or value == "":
 1400|         return None
 1401|     try:
 1402|         return _VOLATILITY_REGIME_LABEL.get(int(float(value)))
 1403|     except (TypeError, ValueError):
 1404|         return None
STUBS (callees outside this flow - signature + first docstring line only)
- control_plane.dashboard_api:_resolve_run  src/control_plane/dashboard_api.py:85  `def _resolve_run(instrument: str, run_id: str | None = None) -> RunContext | None:`  - Resolve a backtest run for an instrument.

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


============================== PACKET C-0091 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0091 (tier C) - root control_plane.server:ControlPlaneServer.start
- Intended behaviour (spec):
  [control_plane] (authority: docs/reference/control-plane.md; CLAUDE.md 3.3, 4 (localhost-only, no auth/TLS))
  - Internal control plane that orchestrates EXISTING CLI workflows without changing engine internals. Localhost-only, no auth/TLS.
  - registry.py is the single source of truth for command metadata (args schema, category, tutorial stage, artifact patterns); jobs.py is a threaded subprocess executor with persisted run records, log capture and artifact discovery.
  [control_plane.dashboard_api] (authority: src/control_plane/dashboard_api.py module docstring)
  - Read-only data API for the Trading Dashboard: reads straight from disk files, no src.* imports (avoids import-time side effects), stateless and thread-safe.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): TradingDashboardAPI.equity_curve_payload -> TradingDashboardAPI.executive_payload [i] -> _session_bucket_ui -> resolve_artifacts -> _iter_runs -> _parquet_layers -> _read_json -> _abs
- Called from: control_plane.server:create_handler
KNOWN (already recorded - do NOT re-report these):
- F-038: In the gate-ON fusion the "RR" engine is a GAUSSIAN DUPLICATE — rr_fusion degrades to gaussian on ~all candidate bars [FIX SHIPPED — rr_fusi

CODE (only these functions are under review; STUBS are context only)
### control_plane.dashboard_api:TradingDashboardAPI.equity_curve_payload  (src/control_plane/dashboard_api.py:997-1040)
  997|     def equity_curve_payload(self, instrument: str = "EURUSD", run_id: str | None = None) -> dict[str, Any]:
  998|         """
  999|         Cumulative PnL curve from a run's INSTRUMENT_trades.csv.
 1000|         ``run_id`` selects a specific backtest run; when omitted the latest run
 1001|         is used (backward compatible). Downsampled to last-value-per-date.
 1002|         """
 1003|         run = _resolve_run(instrument, run_id)
 1004|         if run is None or not run.trades_path.exists():
 1005|             return {"curve": [], "run_id": run_id}
 1006|         csv_path = run.trades_path
 1007| 
 1008|         rows = []
 1009|         try:
 1010|             with open(csv_path, newline="", encoding="utf-8") as f:
 1011|                 reader = csv.DictReader(f)
 1012|                 for row in reader:
 1013|                     try:
 1014|                         rows.append({
 1015|                             "opened_at":    row.get("opened_at", ""),
 1016|                             "pnl_rr_net":   _safe_float(row.get("pnl_rr_net"), 0.0),
 1017|                             "capital_after": _safe_float(row.get("capital_after", 0.0)),
 1018|                         })
 1019|                     except Exception:
 1020|                         continue
 1021|         except Exception:
 1022|             return {"curve": []}
 1023| 
 1024|         # Sort by opened_at (ISO strings sort lexicographically)
 1025|         rows.sort(key=lambda r: r["opened_at"])
 1026| 
 1027|         # Accumulate cumulative PnL, then downsample to last-per-date
 1028|         cumulative = 0.0
 1029|         # date → (cumulative_pnl_rr, capital_after)
 1030|         by_date: dict[str, tuple[float, float]] = {}
 1031|         for r in rows:
 1032|             cumulative += r["pnl_rr_net"]
 1033|             date = r["opened_at"][:10]  # YYYY-MM-DD
 1034|             by_date[date] = (round(cumulative, 4), r["capital_after"])
 1035| 
 1036|         curve = [
 1037|             {"date": d, "cumulative_pnl_rr": v[0], "capital": v[1]}
 1038|             for d, v in sorted(by_date.items())
 1039|         ]
 1040|         return {"curve": curve, "run_id": run.run_id}

### control_plane.dashboard_api:TradingDashboardAPI.executive_payload  (src/control_plane/dashboard_api.py:1080-1194)
 1080|     def executive_payload(self, instrument: str = "EURUSD", run_id: str | None = None) -> dict[str, Any]:
 1081|         """
 1082|         Consolidated read-only payload for the Executive Overview page, computed
 1083|         from a SINGLE backtest run's trades + summary.
 1084| 
 1085|         ``run_id`` selects the run (default: latest). The alerts block is marked
 1086|         ``yet_to_integrate`` — deriving alerts from run invariants is a future
 1087|         phase per product decision.
 1088|         """
 1089|         run = _resolve_run(instrument, run_id)
 1090|         if run is None:
 1091|             return {
 1092|                 "instrument": instrument, "run_id": run_id, "ok": False,
 1093|                 "error": "no backtest run found for this instrument/run_id",
 1094|             }
 1095| 
 1096|         # Load trades into simple dicts (small run corpora).
 1097|         trades: list[dict] = []
 1098|         if run.trades_path.exists():
 1099|             try:
 1100|                 with open(run.trades_path, newline="", encoding="utf-8") as f:
 1101|                     for row in csv.DictReader(f):
 1102|                         trades.append(row)
 1103|             except Exception:
 1104|                 trades = []
 1105| 
 1106|         pnl = [float(_safe_float(t.get("pnl_rr_net"), 0.0) or 0.0) for t in trades]
 1107|         n       = len(pnl)
 1108|         gross_w = sum(p for p in pnl if p > 0)
 1109|         gross_l = abs(sum(p for p in pnl if p < 0))
 1110|         wins    = sum(1 for p in pnl if p > 0)
 1111|         losses  = n - wins
 1112|         avg_w   = (gross_w / wins) if wins else 0.0
 1113|         avg_l   = (gross_l / losses) if losses else 0.0
 1114|         total   = sum(pnl)
 1115| 
 1116|         kpis = {
 1117|             "total_pnl_rr_net": round(total, 4),
 1118|             "win_rate_pct":     round(wins / n * 100, 2) if n else None,
 1119|             "profit_factor":    round(gross_w / gross_l, 4) if gross_l > 0 else None,
 1120|             "avg_rr_win":       round(avg_w, 4),
 1121|             "avg_rr_loss":      round(avg_l, 4),
 1122|             "expectancy_rr":    round(total / n, 4) if n else None,
 1123|             "n_trades":         n,
 1124|         }
 1125| 
 1126|         # PnL over time (cumulative, last-value-per-date).
 1127|         cum = 0.0
 1128|         by_date: dict[str, float] = {}
 1129|         for i, p in enumerate(pnl):
 1130|             cum += p
 1131|             d = (trades[i].get("opened_at") or "")[:10]
 1132|             by_date[d] = round(cum, 4)
 1133|         pnl_over_time = [{"date": d, "cumulative_pnl_rr": v} for d, v in sorted(by_date.items())]
 1134| 
 1135|         # Session equity + win rate by session (buckets: asian/london/ny/overlap).
 1136|         bucket_pnl:   dict[str, list[float]] = {k: [] for k in ("asian", "london", "ny", "overlap")}
 1137|         bucket_win:   dict[str, int] = {k: 0 for k in bucket_pnl}
 1138|         bucket_total: dict[str, int] = {k: 0 for k in bucket_pnl}
 1139|         for i, p in enumerate(pnl):
 1140|             b = _session_bucket_ui(trades[i].get("session"))
 1141|             if b is None:
 1142|                 continue
 1143|             bucket_pnl[b].append(p)
 1144|             bucket_total[b] += 1
 1145|             if p > 0:
 1146|                 bucket_win[b] += 1
 1147| 
 1148|         session_equity = {
 1149|             k: [round(sum(vals[: i + 1]), 4) for i in range(len(vals))]
 1150|             for k, vals in bucket_pnl.items()
 1151|         }
 1152|         win_rate_by_session = {
 1153|             k: round(bucket_win[k] / bucket_total[k] * 100, 2) if bucket_total[k] else None
 1154|             for k in bucket_pnl
 1155|         }
 1156| 
 1157|         # Opportunity density heatmap rows [{year, cells:[12]}] from summary monthly_pnl.
 1158|         summary = _read_json(run.summary_path) if run.summary_path.exists() else {}
 1159|         monthly = (summary or {}).get("monthly_pnl", {}) if isinstance(summary, dict) else {}
 1160|         cell_by_year_month: dict[str, dict[int, float]] = {}
 1161|         if isinstance(monthly, dict):
 1162|             for ym, v in monthly.items():
 1163|                 if isinstance(ym, str) and len(ym) >= 7 and ym[:4].isdigit():
 1164|                     year = int(ym[:4])
 1165|                     mon  = int(ym[5:7])
 1166|                     if 1 <= mon <= 12 and isinstance(v, (int, float)):
 1167|                         cell_by_year_month.setdefault(str(year), {})[mon - 1] = float(v)
 1168|         opportunity_density = []
 1169|         for year in sorted(cell_by_year_month, reverse=True):
 1170|             cells = [round(cell_by_year_month[year].get(m, 0.0), 1) for m in range(12)]
 1171|             opportunity_density.append({"year": int(year), "cells": cells})
 1172| 
 1173|         # Linked logs/parquet artifacts (runid -> logs/trace/parquet).
 1174|         linked = None
 1175|         try:
 1176|             from utils.run_linkage import resolve_artifacts  # noqa: F401
 1177|             linked = resolve_artifacts(instrument, run.run_id)
 1178|             linked.pop("resolved_run", None)
 1179|         except Exception:
 1180|             linked = None
 1181| 
 1182|         return {
 1183|             "instrument": instrument,
 1184|             "run_id":     run.run_id,
 1185|             "ok":         True,
 1186|             "kpis":                 kpis,
 1187|             "pnl_over_time":        pnl_over_time,
 1188|             "session_equity":       session_equity,
 1189|             "win_rate_by_session":  win_rate_by_session,
 1190|             "opportunity_density":  opportunity_density,
 1191|             # Alerts derived from run invariants — FUTURE PHASE (product decision).
 1192|             "alerts":               {"status": "yet_to_integrate", "items": []},
 1193|             "linkage":              linked,
 1194|         }

### control_plane.dashboard_api:_session_bucket_ui  (src/control_plane/dashboard_api.py:1375-1387)
 1375| def _session_bucket_ui(value: Any) -> str | None:
 1376|     """Map a trade's session field to an Executive UI bucket ('asian'/'london'/'ny'/'overlap')."""
 1377|     if value is None:
 1378|         return None
 1379|     s = str(value).strip()
 1380|     if s == "":
 1381|         return None
 1382|     # Ordinal float (e.g. "1.0") -> name.
 1383|     try:
 1384|         s = _SESSION_ORDINAL_TO_NAME.get(int(float(s)), s)
 1385|     except (ValueError, TypeError):
 1386|         pass
 1387|     return _SESSION_UI_NAME.get(s.upper().replace(" ", ""))

### utils.run_linkage:resolve_artifacts  (src/utils/run_linkage.py:92-185)
   92| def resolve_artifacts(instrument: str, run_id: str | None = None) -> dict[str, Any]:
   93|     """Resolve the full artifact set linked to a backtest run_id.
   94| 
   95|     Returns:
   96|       {
   97|         "run_id": str,                 # normalized (None if unresolved)
   98|         "instrument": str,
   99|         "resolved_run": { ... } | None,# direct results/ backtest dir handle
  100|         "logs": { "dir": str|None, "sources": [ "str" ], "has_parquet": bool },
  101|         "parquet": [ {"dir": str, "hidden_matches": [str]} ],
  102|         "method": "named"|"manifest"|"registry"|"none",
  103|       }
  104|     """
  105|     runs = _iter_runs(instrument)
  106|     target = None
  107|     if runs:
  108|         target = runs[-1] if run_id is None else next(
  109|             (d for d in runs if d.name == run_id), None
  110|         )
  111| 
  112|     result: dict[str, Any] = {
  113|         "run_id": target.name if target else (run_id or None),
  114|         "instrument": instrument,
  115|         "resolved_run": None,
  116|         "logs": {"dir": None, "sources": [], "has_parquet": False},
  117|         "parquet": [],
  118|         "method": "none",
  119|     }
  120| 
  121|     if target is not None:
  122|         result["resolved_run"] = {
  123|             "run_id": target.name,
  124|             "dir": str(target),
  125|             "has_summary": (target / f"{instrument}_summary.json").exists(),
  126|             "has_trades": (target / f"{instrument}_trades.csv").exists(),
  127|             "has_events": (target / f"{instrument}_events.jsonl").exists(),
  128|             "has_telemetry": (target / f"{instrument}_crt_telemetry.jsonl").exists(),
  129|         }
  130| 
  131|         # 1) Named: logs/<INSTR>/ subdirs that contain known artifact names.
  132|         inst_logs = LOGS_DIR / instrument
  133|         if inst_logs.is_dir():
  134|             for sub in sorted(inst_logs.iterdir()):
  135|                 if not sub.is_dir():
  136|                     continue
  137|                 has = [n for n in _ARTIFACT_NAMES if (sub / n).exists()]
  138|                 if has:
  139|                     result["logs"]["dir"] = str(sub)
  140|                     result["logs"]["sources"] = [f"{sub.name}/{n}" for n in has]
  141|                     result["logs"]["has_parquet"] = any(n.endswith(".parquet") for n in has)
  142| 
  143|         # 2) Manifest join: top-level parquet layers that reference this run.
  144|         for layer in _parquet_layers(result["run_id"]):
  145|             result["parquet"].append({"dir": str(layer), "hidden_matches": []})
  146| 
  147|         if result["logs"]["dir"] or result["parquet"]:
  148|             result["method"] = "named"
  149|             return result
  150| 
  151|     # 3) Explicit registry. Must run even when no results/ dir exists — isolated
  152|     # dual-construction emits leave JSONL under logs/dual_construction_* and
  153|     # delete the scratch ledger, so named/manifest never fire for those ids.
  154|     if not result["run_id"]:
  155|         return result
  156|     reg = _read_json(REGISTRY_PATH)
  157|     if isinstance(reg, dict):
  158|         entry = (reg.get(instrument) or {}).get(result["run_id"])
  159|         if isinstance(entry, dict):
  160|             logs_dir = entry.get("logs_dir")
  161|             pq = [p for p in (entry.get("parquet_globs") or []) if p]
  162|             if logs_dir:
  163|                 result["logs"]["dir"] = _abs(str(logs_dir))
  164|                 result["logs"]["sources"] = [str(logs_dir)]
  165|                 result["logs"]["has_parquet"] = any(
  166|                     Path(_abs(str(p))).exists() for p in pq
  167|                 ) or any(
  168|                     Path(result["logs"]["dir"]).glob("*.parquet")
  169|                 ) or any(
  170|                     Path(result["logs"]["dir"]).glob("*/*.parquet")
  171|                 )
  172|             result["parquet"].extend(
  173|                 {"dir": _abs(str(p)), "hidden_matches": []} for p in pq
  174|             )
  175|             if entry.get("scoreboard_dir"):
  176|                 result["scoreboard_dir"] = _abs(str(entry["scoreboard_dir"]))
  177|             if entry.get("source_run_id"):
  178|                 result["source_run_id"] = entry["source_run_id"]
  179|             if isinstance(entry.get("schema_bridge"), dict):
  180|                 result["schema_bridge"] = entry["schema_bridge"]
  181|             if result["logs"]["dir"] or result["parquet"]:
  182|                 result["method"] = "registry"
  183|                 return result
  184| 
  185|     return result

### utils.run_linkage:_iter_runs  (src/utils/run_linkage.py:58-64)
   58| def _iter_runs(instrument: str) -> list[Path]:
   59|     """Backtest run dirs for an instrument (same shape as dashboard_api)."""
   60|     out: list[Path] = []
   61|     for d in sorted(RESULTS_DIR.glob(f"run_*_{instrument}/")):
   62|         if d.is_dir() and (d / f"{instrument}_trades.csv").exists():
   63|             out.append(d)
   64|     return out

### utils.run_linkage:_parquet_layers  (src/utils/run_linkage.py:67-89)
   67| def _parquet_layers(run_id: str | None = None) -> list[Path]:
   68|     """Top-level Logs Parquet layer dirs whose NAME could plausibly reference ``run_id``.
   69| 
   70|     The only consumer (``resolve_artifacts``) keeps a layer solely when
   71|     ``run_id in layer.name`` — a recursive ``rglob("*.parquet")`` over every
   72|     subdirectory of ``logs/`` to confirm parquet presence is wasted work when
   73|     the name predicate already excludes almost everything (measured: this was
   74|     ~1.1s of a 1.76s total request). Filter by name FIRST (cheap), then confirm
   75|     parquet presence only for directories that already match, via a bounded
   76|     non-recursive glob (one level of hive partitioning) instead of a full
   77|     recursive walk.
   78|     """
   79|     out: list[Path] = []
   80|     if not LOGS_DIR.is_dir():
   81|         return out
   82|     for cand in LOGS_DIR.iterdir():
   83|         if not cand.is_dir():
   84|             continue
   85|         if run_id and run_id not in cand.name:
   86|             continue
   87|         if any(cand.glob("*.parquet")) or any(cand.glob("*/*.parquet")):
   88|             out.append(cand)
   89|     return out

### utils.run_linkage:_abs  (src/utils/run_linkage.py:50-55)
   50| def _abs(p: str) -> str:
   51|     """Resolve a registry path. Repo-relative stays portable; absolute is kept."""
   52|     path = Path(p)
   53|     if not path.is_absolute():
   54|         path = REPO_ROOT / path
   55|     return str(path)
STUBS (callees outside this flow - signature + first docstring line only)
- control_plane.dashboard_api:_resolve_run  src/control_plane/dashboard_api.py:85  `def _resolve_run(instrument: str, run_id: str | None = None) -> RunContext | None:`  - Resolve a backtest run for an instrument.
- control_plane.dashboard_api:_safe_float  src/control_plane/dashboard_api.py:1407  `def _safe_float(value: Any, default: float | None = None) -> float | None:`  - Cast value to float, return default on failure.
- control_plane.dashboard_api:_read_json  src/control_plane/dashboard_api.py:38  `def _read_json(path: Path) -> dict | list | None:`  - Read and parse a JSON file. Returns None on any error.
TRIVIAL (omitted, <= 4 lines): _read_json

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


============================== PACKET C-0092 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0092 (tier C) - root control_plane.server:ControlPlaneServer.start
- Intended behaviour (spec):
  [control_plane] (authority: docs/reference/control-plane.md; CLAUDE.md 3.3, 4 (localhost-only, no auth/TLS))
  - Internal control plane that orchestrates EXISTING CLI workflows without changing engine internals. Localhost-only, no auth/TLS.
  - registry.py is the single source of truth for command metadata (args schema, category, tutorial stage, artifact patterns); jobs.py is a threaded subprocess executor with persisted run records, log capture and artifact discovery.
  [control_plane.registry] (authority: docs/reference/control-plane.md Components; CLAUDE.md 3.3 (CommandSpec: name / category / argv template / params); docs/reference/cli-matrix.md (generated from the registry))
  - CommandSpec entries drive the UI and the CLI matrix; the command line built for a run must follow the spec argv template with caller-supplied params merged over declared defaults.
  - docs/reference/cli-matrix.md is auto-generated from the registry and is authoritative for how to run a command.
  [control_plane.jobs] (authority: docs/reference/control-plane.md Components (jobs.py); src/control_plane/jobs.py module docstring)
  - JobManager queues and runs commands as subprocesses on threads; run records are persisted; logs captured; artifacts discovered by the spec's artifact patterns.
  - API supports run start, list, get, logs, artifacts and stop (docs/reference/control-plane.md routes).
  [control_plane.server] (authority: docs/reference/control-plane.md; src/control_plane/server.py module docstring; CLAUDE.md 4)
  - Stdlib HTTP server (localhost:8787): GET /commands, POST /commands/{id}/runs, GET /runs, /runs/{id}, /runs/{id}/logs, /runs/{id}/artifacts, POST /runs/{id}/stop. Localhost only, no auth/TLS.
  [control_plane.dashboard_api] (authority: src/control_plane/dashboard_api.py module docstring)
  - Read-only data API for the Trading Dashboard: reads straight from disk files, no src.* imports (avoids import-time side effects), stateless and thread-safe.
  [control_plane.retrieval_api] (authority: src/control_plane/retrieval_api.py module docstring)
  - KnowledgeAPI: truth-tier RAG surface; returns {"ok": bool, ...} and never raises to the HTTP layer; pipeline is dependency-injected when provided.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): TradingDashboardAPI.backtest_history_payload -> KnowledgeAPI.search_payload [i] -> Retriever.format_for_claude [i] -> Retriever._suffix -> ControlPlaneAPI.commands_payload [i] -> workflow_stage_order -> JobManager.list_commands [i] -> ControlPlaneAPI.files_payload [i]
- Called from: control_plane.server:create_handler, retrieval.claude_integration:format_context, scripts.rag_index:cmd_query
KNOWN (already recorded - do NOT re-report these):
- F-038: In the gate-ON fusion the "RR" engine is a GAUSSIAN DUPLICATE — rr_fusion degrades to gaussian on ~all candidate bars [FIX SHIPPED — rr_fusi

CODE (only these functions are under review; STUBS are context only)
### control_plane.dashboard_api:TradingDashboardAPI.backtest_history_payload  (src/control_plane/dashboard_api.py:1198-1233)
 1198|     def backtest_history_payload(self) -> dict[str, Any]:
 1199|         """
 1200|         List all p5_calibration_*.json files in results/, sorted by mtime desc.
 1201|         """
 1202|         files = sorted(
 1203|             REPO_ROOT.glob("results/p5_calibration_*.json"),
 1204|             key=lambda p: p.stat().st_mtime,
 1205|             reverse=True,
 1206|         )
 1207| 
 1208|         backtests = []
 1209|         for p in files:
 1210|             try:
 1211|                 data = json.loads(p.read_text(encoding="utf-8"))
 1212|                 ev   = data.get("eval") or {}
 1213|                 tm   = data.get("train_metrics") or {}
 1214|                 mtime_iso = datetime.fromtimestamp(
 1215|                     p.stat().st_mtime, tz=timezone.utc
 1216|                 ).strftime("%Y-%m-%dT%H:%M:%SZ")
 1217|                 backtests.append({
 1218|                     "filename":            p.name,
 1219|                     "version":             data.get("version", p.stem),
 1220|                     "n_samples":           data.get("n_samples"),
 1221|                     "corr_expected_rr":    ev.get("corr_expected_rr"),
 1222|                     "calibration_error":   ev.get("calibration_error"),
 1223|                     "verdict":             data.get("verdict"),
 1224|                     "integration_approved": data.get("integration_approved"),
 1225|                     "trained_at":          tm.get("trained_at") or data.get("trained_at"),
 1226|                     "mtime":               mtime_iso,
 1227|                 })
 1228|             except json.JSONDecodeError:
 1229|                 backtests.append({"filename": p.name, "error": "parse error"})
 1230|             except Exception as exc:
 1231|                 backtests.append({"filename": p.name, "error": str(exc)})
 1232| 
 1233|         return {"backtests": backtests}

### control_plane.retrieval_api:KnowledgeAPI.search_payload  (src/control_plane/retrieval_api.py:42-122)
   42|     def search_payload(
   43|         self,
   44|         q: str,
   45|         top_k: int = 10,
   46|         truth_class: str | None = None,
   47|         include_historical: bool = True,
   48|         explain: bool = False,
   49|     ) -> dict[str, Any]:
   50|         try:
   51|             if not q or not str(q).strip():
   52|                 return {"ok": False, "error": "q is required"}
   53|             pipe = self._pipe()
   54|             ctx = pipe.retriever.retrieve(
   55|                 str(q),
   56|                 top_k=int(top_k),
   57|                 domain_filter=truth_class or None,
   58|                 include_historical=bool(include_historical),
   59|             )
   60|             spans = []
   61|             for c in ctx.chunks:
   62|                 spans.append(
   63|                     {
   64|                         "chunk_id": c.chunk_id,
   65|                         "filepath": c.filepath,
   66|                         "start_line": c.start_line,
   67|                         "end_line": c.end_line,
   68|                         "truth_class": c.truth_class,
   69|                         "authority_rank": c.authority_rank,
   70|                         "lifecycle_status": c.lifecycle_status,
   71|                         "status_evidence": c.status_evidence,
   72|                         "heading": c.heading,
   73|                         "score": c.score,
   74|                         "content_sha": c.content_sha,
   75|                         "confidence": c.confidence,
   76|                         "text": c.text,
   77|                         "ids": c.ids,
   78|                     }
   79|                 )
   80|             by_class = {
   81|                 tc: [
   82|                     {
   83|                         "chunk_id": c.chunk_id,
   84|                         "filepath": c.filepath,
   85|                         "start_line": c.start_line,
   86|                         "end_line": c.end_line,
   87|                         "lifecycle_status": c.lifecycle_status,
   88|                         "score": c.score,
   89|                         "heading": c.heading,
   90|                         "text": c.text[:500],
   91|                     }
   92|                     for c in lst
   93|                 ]
   94|                 for tc, lst in ctx.by_truth_class.items()
   95|             }
   96|             flags = [
   97|                 {
   98|                     "kind": f.kind,
   99|                     "symbol_or_id": f.symbol_or_id,
  100|                     "truth_classes": f.truth_classes,
  101|                     "chunk_ids": f.chunk_ids,
  102|                     "detail": f.detail,
  103|                     "conflict": f.conflict,
  104|                 }
  105|                 for f in ctx.divergence_flags
  106|             ]
  107|             out: dict[str, Any] = {
  108|                 "ok": True,
  109|                 "query": ctx.query,
  110|                 "retrieval_time_ms": ctx.retrieval_time_ms,
  111|                 "total_spans": ctx.total_chunks,
  112|                 "truth_classes": sorted(ctx.domains_covered),
  113|                 "by_truth_class": by_class,
  114|                 "spans": spans,
  115|                 "divergence_flags": flags,
  116|                 "registry_hits": ctx.registry_hits,
  117|             }
  118|             if explain:
  119|                 out["formatted"] = pipe.retriever.format_for_claude(ctx)
  120|             return out
  121|         except Exception as exc:  # noqa: BLE001
  122|             return {"ok": False, "error": str(exc), "query": q}

### retrieval.retriever:Retriever.format_for_claude  (src/retrieval/retriever.py:167-226)
  167|     def format_for_claude(self, ctx: ContextAssembly) -> str:
  168|         """Tier-partitioned prompt block — never a blended paragraph."""
  169|         lines = [
  170|             "## Retrieved Context (truth-tier RAG)",
  171|             "",
  172|             f"Query: `{ctx.query}`",
  173|             f"Truth classes: {', '.join(sorted(ctx.domains_covered))}",
  174|             f"Retrieval time: {ctx.retrieval_time_ms}ms",
  175|             f"Total spans: {ctx.total_chunks}  ·  ~{ctx.total_tokens} tokens",
  176|             "",
  177|         ]
  178|         if ctx.divergence_flags:
  179|             lines.append("### Divergence flags")
  180|             for fl in ctx.divergence_flags:
  181|                 lines.append(
  182|                     f"- **{fl.kind}**: {fl.detail or fl.symbol_or_id} "
  183|                     f"(classes={fl.truth_classes})"
  184|                 )
  185|             lines.append("")
  186| 
  187|         order = ["CURRENT", "RECORDED", "INTENDED", "REFERENCE", "HISTORICAL"]
  188|         seen = set()
  189|         for tc in order + sorted(ctx.by_truth_class):
  190|             if tc in seen or tc not in ctx.by_truth_class:
  191|                 continue
  192|             seen.add(tc)
  193|             lines.append(f"### Truth class: {tc}")
  194|             lines.append("")
  195|             for i, chunk in enumerate(ctx.by_truth_class[tc], 1):
  196|                 marker = ""
  197|                 if chunk.lifecycle_status and chunk.lifecycle_status != "LIVE":
  198|                     marker = f"  ·  **{chunk.lifecycle_status}**"
  199|                 lines.append(f"#### [{tc}:{i}] `{chunk.filepath}`{marker}")
  200|                 if chunk.heading:
  201|                     lines.append(f"**Section:** {chunk.heading}")
  202|                 lines.append(
  203|                     f"**Score:** {chunk.score:.3f}  ·  "
  204|                     f"**Lines:** {chunk.start_line}–{chunk.end_line}  ·  "
  205|                     f"**sha:** `{chunk.content_sha[:12]}`"
  206|                 )
  207|                 if chunk.confidence:
  208|                     lines.append(f"**Confidence:** {chunk.confidence}")
  209|                 lines.append("")
  210|                 lines.append("```" + self._suffix(chunk.filepath))
  211|                 lines.append(chunk.text[:800])
  212|                 if len(chunk.text) > 800:
  213|                     lines.append("... (truncated)")
  214|                 lines.append("```")
  215|                 lines.append("")
  216| 
  217|         if ctx.registry_hits:
  218|             lines.append("### Registry records (exact)")
  219|             for rec in ctx.registry_hits[:10]:
  220|                 lines.append(
  221|                     f"- `{rec.get('id')}` [{rec.get('type')}] "
  222|                     f"status={rec.get('status')} — {str(rec.get('conclusion', ''))[:160]}"
  223|                 )
  224|             lines.append("")
  225| 
  226|         return "\n".join(lines)

### retrieval.retriever:Retriever._suffix  (src/retrieval/retriever.py:253-262)
  253|     def _suffix(filepath: str) -> str:
  254|         ext = filepath.rsplit(".", 1)[-1].lower() if "." in filepath else ""
  255|         return {
  256|             "py": "python",
  257|             "md": "markdown",
  258|             "yaml": "yaml",
  259|             "yml": "yaml",
  260|             "json": "json",
  261|             "jsonl": "json",
  262|         }.get(ext, "")

### control_plane.server:ControlPlaneAPI.commands_payload  (src/control_plane/server.py:98-105)
   98|     def commands_payload(self) -> dict[str, Any]:
   99|         commands = [command_spec_to_json(spec) for spec in self.manager.list_commands()]
  100|         categories = sorted({cmd["category"] for cmd in commands})
  101|         return {
  102|             "commands": commands,
  103|             "categories": categories,
  104|             "workflow_stages": list(workflow_stage_order()),
  105|         }

### control_plane.server:ControlPlaneAPI.files_payload  (src/control_plane/server.py:159-167)
  159|     def files_payload(self, glob_pattern: str) -> dict[str, Any]:
  160|         if not glob_pattern:
  161|             return {"files": []}
  162|         matches = sorted(
  163|             p.relative_to(REPO_ROOT).as_posix()
  164|             for p in REPO_ROOT.glob(glob_pattern)
  165|             if p.is_file()
  166|         )
  167|         return {"files": matches}
STUBS (callees outside this flow - signature + first docstring line only)
- control_plane.retrieval_api:KnowledgeAPI._pipe  src/control_plane/retrieval_api.py:26  `def _pipe(self) -> Any:`
- control_plane.registry:command_spec_to_json  src/control_plane/registry.py:1271  `def command_spec_to_json(spec: CommandSpec) -> dict[str, Any]:`
TRIVIAL (omitted, <= 4 lines): workflow_stage_order, JobManager.list_commands

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.retrieve[2]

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


============================== PACKET C-0093 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0093 (tier C) - root control_plane.server:ControlPlaneServer.start
- Intended behaviour (spec):
  [control_plane] (authority: docs/reference/control-plane.md; CLAUDE.md 3.3, 4 (localhost-only, no auth/TLS))
  - Internal control plane that orchestrates EXISTING CLI workflows without changing engine internals. Localhost-only, no auth/TLS.
  - registry.py is the single source of truth for command metadata (args schema, category, tutorial stage, artifact patterns); jobs.py is a threaded subprocess executor with persisted run records, log capture and artifact discovery.
  [control_plane.dot_graph_context] (authority: src/control_plane/dot_graph_context.py module docstring)
  - Resolves which flow a run belongs to and loads that flow's dependency-graph slice (flow_graphs/<flow>.dot from flow_context/<flow>.json); with no flow match, falls back to a bounded 1-hop neighbourhood of the executed modules from the global graph.dot. Edges are ARCHITECTURAL, not runtime call edges.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): build_flow_code_context -> _module_to_path -> _top_level_symbols -> extract_graph_context [i] -> _executed_modules -> resolve_flow -> _parse_edges -> _neighbors
- Called from: control_plane.dot_graph_context:build_module_code_context, control_plane.dot_graph_context:module_neighbors, control_plane.dot_graph_context:module_role, control_plane.server:create_handler

CODE (only these functions are under review; STUBS are context only)
### control_plane.dot_graph_context:build_flow_code_context  (src/control_plane/dot_graph_context.py:255-266)
  255| def build_flow_code_context(flow_manifest: dict[str, Any], repo_root: Path) -> list[dict[str, Any]]:
  256|     """
  257|     Synthesize a `code_context` (same shape as `extract_code_context`) from a flow's member modules,
  258|     so the architecture report works for a Workflow node that has **no run** yet. Bounded.
  259|     """
  260|     out: list[dict[str, Any]] = []
  261|     for module in (flow_manifest.get("modules") or [])[:_MAX_FLOW_MODULES]:
  262|         path = _module_to_path(module, repo_root)
  263|         if not path:
  264|             continue
  265|         out.extend(_top_level_symbols(path)[:_MAX_SYMS_PER_MODULE])
  266|     return out

### control_plane.dot_graph_context:_module_to_path  (src/control_plane/dot_graph_context.py:223-229)
  223| def _module_to_path(module: str, repo_root: Path) -> Path | None:
  224|     parts = module.split(".")
  225|     p = repo_root.joinpath("src", *parts).with_suffix(".py")
  226|     if p.exists():
  227|         return p
  228|     pkg = repo_root.joinpath("src", *parts, "__init__.py")
  229|     return pkg if pkg.exists() else None

### control_plane.dot_graph_context:_top_level_symbols  (src/control_plane/dot_graph_context.py:232-252)
  232| def _top_level_symbols(path: Path) -> list[dict[str, Any]]:
  233|     try:
  234|         source = path.read_text(encoding="utf-8", errors="replace")
  235|         tree = ast.parse(source)
  236|     except (OSError, SyntaxError):
  237|         return []
  238|     lines = source.splitlines(keepends=True)
  239|     out: list[dict[str, Any]] = []
  240|     for node in ast.iter_child_nodes(tree):
  241|         if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
  242|             continue
  243|         start = node.lineno - 1
  244|         end = getattr(node, "end_lineno", start + 1)
  245|         block = textwrap.dedent("".join(lines[start:end]))[:_MAX_SYM_CHARS]
  246|         out.append({
  247|             "file": str(path), "symbol": node.name,
  248|             "kind": "class" if isinstance(node, ast.ClassDef) else "function",
  249|             "start_line": node.lineno, "end_line": end, "code": block,
  250|             "source": "flow_module",
  251|         })
  252|     return out

### control_plane.dot_graph_context:extract_graph_context  (src/control_plane/dot_graph_context.py:128-189)
  128| def extract_graph_context(code_context: list[dict[str, Any]], repo_root: Path) -> dict[str, Any]:
  129|     """
  130|     Architectural graph context for the executed code.
  131| 
  132|     Returns one of:
  133|       flow matched   -> {"available": True, "source": "flow_slice", "flow", "title", "doc",
  134|                          "touched_modules", "edges", "nodes", "edge_count"}
  135|       no flow match  -> {"available": True, "source": "global_neighborhood",
  136|                          "touched_modules", "edges", "nodes", "edge_count"}
  137|       nothing usable -> {"available": False}
  138|     Edges are architectural (``[src, dst]`` = src depends_on dst). Fail-open throughout.
  139|     """
  140|     executed = _executed_modules(code_context, repo_root)
  141|     if not executed:
  142|         return {"available": False}
  143| 
  144|     flow = resolve_flow(code_context, repo_root)
  145| 
  146|     # ── flow slice (preferred) ────────────────────────────────────────────────
  147|     if flow is not None:
  148|         slice_path = repo_root / "flow_graphs" / f"{flow['flow']}.dot"
  149|         try:
  150|             edges = _parse_edges(slice_path.read_text(encoding="utf-8"))
  151|         except OSError:
  152|             edges = []
  153|         if edges:
  154|             members = list(flow.get("modules", []))
  155|             touched = [m for m in executed if m in set(members)] or members
  156|             return {
  157|                 "available": True,
  158|                 "source": "flow_slice",
  159|                 "flow": flow["flow"],
  160|                 "title": flow.get("title", flow["flow"]),
  161|                 "doc": flow.get("doc", ""),
  162|                 "touched_modules": touched,
  163|                 "edges": [[s, d] for s, d in edges],
  164|                 "nodes": [_neighbors(m, edges) for m in touched],
  165|                 "edge_count": len(edges),
  166|             }
  167| 
  168|     # ── global-neighbourhood fallback ─────────────────────────────────────────
  169|     try:
  170|         global_edges = _parse_edges((repo_root / "graph.dot").read_text(encoding="utf-8"))
  171|     except OSError:
  172|         return {"available": False}
  173|     if not global_edges:
  174|         return {"available": False}
  175| 
  176|     touched = executed[:_MAX_GRAPH_NODES]
  177|     touched_set = set(touched)
  178|     nbr_edges: set[tuple[str, str]] = set()
  179|     for src, dst in global_edges:
  180|         if src in touched_set or dst in touched_set:
  181|             nbr_edges.add((src, dst))
  182|     return {
  183|         "available": True,
  184|         "source": "global_neighborhood",
  185|         "touched_modules": touched,
  186|         "edges": sorted([s, d] for s, d in nbr_edges),
  187|         "nodes": [_neighbors(m, list(nbr_edges)) for m in touched],
  188|         "edge_count": len(nbr_edges),
  189|     }

### control_plane.dot_graph_context:_executed_modules  (src/control_plane/dot_graph_context.py:58-64)
   58| def _executed_modules(code_context: list[dict[str, Any]], repo_root: Path) -> list[str]:
   59|     seen: list[str] = []
   60|     for entry in code_context or []:
   61|         mod = _file_to_module(entry.get("file", ""), repo_root)
   62|         if mod and mod not in seen:
   63|             seen.append(mod)
   64|     return seen

### control_plane.dot_graph_context:resolve_flow  (src/control_plane/dot_graph_context.py:95-124)
   95| def resolve_flow(code_context: list[dict[str, Any]], repo_root: Path) -> dict[str, Any] | None:
   96|     """
   97|     Pick the flow whose membership best matches the executed modules.
   98| 
   99|     Score = module-set overlap, +2 if the flow entrypoint is among the executed modules,
  100|     +0.5 per manifest keyword found inside an executed module name (tiebreaker). A flow qualifies
  101|     on module overlap OR an entrypoint match; None only if neither a member nor the entrypoint ran.
  102|     """
  103|     executed = _executed_modules(code_context, repo_root)
  104|     if not executed:
  105|         return None
  106|     exec_set = set(executed)
  107|     best: dict[str, Any] | None = None
  108|     best_score = 0.0
  109|     for man in _load_manifests(repo_root):
  110|         modules = set(man.get("modules", []))
  111|         # A flow matches if any of its modules ran OR its entrypoint ran. The entrypoint is
  112|         # definitionally part of the flow but is usually NOT listed in `modules` (it is the harness
  113|         # that runs the spine, e.g. runtime.backtest_v2) — so its bonus must be counted BEFORE the
  114|         # skip, otherwise a clean entrypoint-only run (the common case) resolves to no flow.
  115|         score = float(len(exec_set & modules))
  116|         if man.get("entrypoint") in exec_set:
  117|             score += 2.0
  118|         if score == 0.0:
  119|             continue                      # neither a member nor the entrypoint ran → not this flow
  120|         kws = man.get("keywords", [])
  121|         score += 0.5 * sum(1 for kw in kws if any(kw in m for m in executed))
  122|         if score > best_score:
  123|             best_score, best = score, man
  124|     return best

### control_plane.dot_graph_context:_neighbors  (src/control_plane/dot_graph_context.py:73-81)
   73| def _neighbors(module: str, edges: list[tuple[str, str]]) -> dict[str, list[str]]:
   74|     """depends_on = outgoing imports; imported_by = incoming (upstream consumers / impact radius)."""
   75|     depends_on = sorted({dst for src, dst in edges if src == module})
   76|     imported_by = sorted({src for src, dst in edges if dst == module})
   77|     return {
   78|         "module": module,
   79|         "depends_on": depends_on[:_MAX_NEIGHBORS],
   80|         "imported_by": imported_by[:_MAX_NEIGHBORS],
   81|     }
STUBS (callees outside this flow - signature + first docstring line only)
- control_plane.dot_graph_context:_file_to_module  src/control_plane/dot_graph_context.py:37  `def _file_to_module(file_path: str, repo_root: Path) -> str | None:`  - Map an executed source file to its `graph.dot` node name.
- control_plane.dot_graph_context:_load_manifests  src/control_plane/dot_graph_context.py:85  `def _load_manifests(repo_root: Path) -> list[dict[str, Any]]:`
TRIVIAL (omitted, <= 4 lines): _parse_edges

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


============================== PACKET C-0100 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0100 (tier C) - root control_plane.server:ControlPlaneServer.start
- Intended behaviour (spec):
  [control_plane] (authority: docs/reference/control-plane.md; CLAUDE.md 3.3, 4 (localhost-only, no auth/TLS))
  - Internal control plane that orchestrates EXISTING CLI workflows without changing engine internals. Localhost-only, no auth/TLS.
  - registry.py is the single source of truth for command metadata (args schema, category, tutorial stage, artifact patterns); jobs.py is a threaded subprocess executor with persisted run records, log capture and artifact discovery.
  [control_plane.jobs] (authority: docs/reference/control-plane.md Components (jobs.py); src/control_plane/jobs.py module docstring)
  - JobManager queues and runs commands as subprocesses on threads; run records are persisted; logs captured; artifacts discovered by the spec's artifact patterns.
  - API supports run start, list, get, logs, artifacts and stop (docs/reference/control-plane.md routes).
  [control_plane.server] (authority: docs/reference/control-plane.md; src/control_plane/server.py module docstring; CLAUDE.md 4)
  - Stdlib HTTP server (localhost:8787): GET /commands, POST /commands/{id}/runs, GET /runs, /runs/{id}, /runs/{id}/logs, /runs/{id}/artifacts, POST /runs/{id}/stop. Localhost only, no auth/TLS.
  [control_plane.report_api] (authority: src/control_plane/report_api.py module docstring)
  - RunReportAPI: Excel generation + Groq LLM analysis for run-history reports; stdlib + openpyxl + urllib; no src.* imports; operates on raw dicts from server routes.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _load_dotenv -> _env_required [i] -> RunReportAPI._build_excel_context [i] -> ControlPlaneAPI.create_run_payload [i] -> JobManager.create_run [i] -> ControlPlaneAPI.stop_payload [i] -> JobManager.stop_run [i]
- Called from: control_plane.report_api:RunReportAPI.llm_analysis, control_plane.server:create_handler

CODE (only these functions are under review; STUBS are context only)
### control_plane.report_api:_load_dotenv  (src/control_plane/report_api.py:35-55)
   35| def _load_dotenv() -> None:
   36|     """
   37|     Parse <repo_root>/.env and populate os.environ for any key not already set.
   38|     Supports KEY=VALUE and KEY="VALUE" lines; ignores comments and blank lines.
   39|     Does NOT override keys already present in the environment.
   40|     """
   41|     env_path = _REPO_ROOT / ".env"
   42|     if not env_path.exists():
   43|         return
   44|     try:
   45|         for line in env_path.read_text(encoding="utf-8").splitlines():
   46|             line = line.strip()
   47|             if not line or line.startswith("#") or "=" not in line:
   48|                 continue
   49|             key, _, val = line.partition("=")
   50|             key = key.strip()
   51|             val = val.strip().strip('"').strip("'")
   52|             if key and key not in os.environ:
   53|                 os.environ[key] = val
   54|     except Exception:
   55|         pass  # fail-open: missing / unreadable .env is not fatal

### control_plane.report_api:RunReportAPI._build_excel_context  (src/control_plane/report_api.py:159-241)
  159|     def _build_excel_context(
  160|         self,
  161|         run: dict[str, Any],
  162|         logs: dict[str, str],
  163|         artifacts: list[dict[str, Any]],
  164|     ) -> str:
  165|         """
  166|         Render the same four Excel sheets as plain text sections.
  167|         This is passed verbatim to the LLM — it sees exactly what the Excel contains.
  168| 
  169|         Budget: ~6 000 chars stdout + ~3 000 chars stderr keeps total prompt
  170|         under ~5 000 tokens (Groq llama3-8b-8192 context = 8 192 tokens).
  171|         """
  172|         lines: list[str] = []
  173| 
  174|         # ── Sheet 1: Summary ─────────────────────────────────────────
  175|         lines.append("=" * 60)
  176|         lines.append("SHEET 1 — RUN SUMMARY")
  177|         lines.append("=" * 60)
  178|         summary_rows = [
  179|             ("Run ID",     run.get("run_id", "")),
  180|             ("Command",    run.get("command_id", "")),
  181|             ("Status",     run.get("status", "")),
  182|             ("Exit Code",  run.get("exit_code", "")),
  183|             ("Started At", run.get("started_at", "")),
  184|             ("Ended At",   run.get("ended_at", "")),
  185|             ("PID",        run.get("pid", "")),
  186|             ("Error",      run.get("error") or ""),
  187|         ]
  188|         for k, v in (run.get("args") or {}).items():
  189|             summary_rows.append((f"arg:{k}", str(v)))
  190|         col_w = max(len(r[0]) for r in summary_rows) + 2
  191|         for field, val in summary_rows:
  192|             lines.append(f"{field:<{col_w}}{val}")
  193| 
  194|         # ── Sheet 2: Stdout ──────────────────────────────────────────
  195|         lines.append("")
  196|         lines.append("=" * 60)
  197|         lines.append("SHEET 2 — STDOUT")
  198|         lines.append("=" * 60)
  199|         stdout_full = (logs.get("stdout") or "").strip()
  200|         if stdout_full:
  201|             # Keep last _STDOUT_CHARS chars; mark if truncated
  202|             if len(stdout_full) > _STDOUT_CHARS:
  203|                 lines.append(f"[... truncated — showing last {_STDOUT_CHARS} chars ...]")
  204|                 lines.append(stdout_full[-_STDOUT_CHARS:])
  205|             else:
  206|                 lines.append(stdout_full)
  207|         else:
  208|             lines.append("(empty)")
  209| 
  210|         # ── Sheet 3: Stderr ──────────────────────────────────────────
  211|         lines.append("")
  212|         lines.append("=" * 60)
  213|         lines.append("SHEET 3 — STDERR")
  214|         lines.append("=" * 60)
  215|         stderr_full = (logs.get("stderr") or "").strip()
  216|         if stderr_full:
  217|             if len(stderr_full) > _STDERR_CHARS:
  218|                 lines.append(f"[... truncated — showing last {_STDERR_CHARS} chars ...]")
  219|                 lines.append(stderr_full[-_STDERR_CHARS:])
  220|             else:
  221|                 lines.append(stderr_full)
  222|         else:
  223|             lines.append("(empty)")
  224| 
  225|         # ── Sheet 4: Artifacts ───────────────────────────────────────
  226|         lines.append("")
  227|         lines.append("=" * 60)
  228|         lines.append("SHEET 4 — ARTIFACTS")
  229|         lines.append("=" * 60)
  230|         if artifacts:
  231|             lines.append(f"{'Path':<70}  {'Exists':<8}  Size (bytes)")
  232|             lines.append("-" * 90)
  233|             for art in artifacts:
  234|                 path   = str(art.get("path", ""))
  235|                 exists = str(art.get("exists", ""))
  236|                 size   = str(art.get("size") or "")
  237|                 lines.append(f"{path:<70}  {exists:<8}  {size}")
  238|         else:
  239|             lines.append("(no artifacts)")
  240| 
  241|         return "\n".join(lines)

### control_plane.jobs:JobManager.create_run  (src/control_plane/jobs.py:218-261)
  218|     def create_run(self, command_id: str, user_args: dict[str, Any] | None = None) -> RunRecord:
  219|         spec = self._spec_by_id.get(command_id)
  220|         if spec is None:
  221|             raise KeyError(f"Unknown command: {command_id}")
  222| 
  223|         merged_args = merge_command_args(spec, user_args or {})
  224|         command_line = build_command_line(spec, merged_args)
  225|         run_id   = uuid.uuid4().hex
  226|         short_id = run_id[:8]
  227| 
  228|         # ── Instrument-aware log directory: logs/{INSTRUMENT}/ ──────────────────
  229|         instrument = _extract_instrument(merged_args, command_id)
  230|         log_dir    = self._logs_root / instrument
  231|         log_dir.mkdir(parents=True, exist_ok=True)
  232|         stdout_path   = log_dir / f"{instrument}_{short_id}.stdout"
  233|         stderr_path   = log_dir / f"{instrument}_{short_id}.stderr"
  234|         combined_path = log_dir / f"{instrument}_{short_id}.log"
  235| 
  236|         # ── Run state JSON: results/{INSTRUMENT}/{INSTRUMENT}_{short_id}.json ───
  237|         state_dir  = self._results_dir / instrument
  238|         state_dir.mkdir(parents=True, exist_ok=True)
  239|         state_path = state_dir / f"{instrument}_{short_id}.json"
  240|         self._state_files[run_id] = state_path
  241| 
  242|         record = RunRecord(
  243|             run_id=run_id,
  244|             command_id=command_id,
  245|             args=merged_args,
  246|             command_line=command_line,
  247|             status="queued",
  248|             started_at=_now_iso(),
  249|             log_paths={
  250|                 "stdout":   str(stdout_path),
  251|                 "stderr":   str(stderr_path),
  252|                 "combined": str(combined_path),
  253|             },
  254|             artifact_paths=[],
  255|         )
  256|         with self._lock:
  257|             self._records[run_id] = record
  258|             self._persist(record)
  259|         worker = threading.Thread(target=self._execute_run, args=(record.run_id,), daemon=True)
  260|         worker.start()
  261|         return record

### control_plane.jobs:JobManager.stop_run  (src/control_plane/jobs.py:263-278)
  263|     def stop_run(self, run_id: str) -> RunRecord:
  264|         with self._lock:
  265|             record = self._records.get(run_id)
  266|             if record is None:
  267|                 raise KeyError(f"Run not found: {run_id}")
  268|             proc = self._processes.get(run_id)
  269|         if proc is None:
  270|             return record
  271|         if proc.poll() is None:
  272|             proc.terminate()
  273|             with self._lock:
  274|                 record = self._records[run_id]
  275|                 record.status = "stopped"
  276|                 record.ended_at = _now_iso()
  277|                 self._persist(record)
  278|         return self.get_run(run_id) or record
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.strict_config:ConfigKeyMissingError.__init__  src/config_layer/strict_config.py:45  `def __init__(`
- control_plane.registry:merge_command_args  src/control_plane/registry.py:1191  `def merge_command_args(spec: CommandSpec, user_args: dict[str, Any] | None) -> dict[str, Any]:`
- control_plane.registry:build_command_line  src/control_plane/registry.py:1219  `def build_command_line(spec: CommandSpec, merged_args: dict[str, Any]) -> list[str]:`
- control_plane.jobs:_extract_instrument  src/control_plane/jobs.py:30  `def _extract_instrument(args: dict[str, Any], command_id: str = "") -> str:`  - Derive instrument/coin label from run args for directory naming.
- control_plane.jobs:_now_iso  src/control_plane/jobs.py:26  `def _now_iso() -> str:`
- control_plane.jobs:JobManager._persist  src/control_plane/jobs.py:157  `def _persist(self, record: RunRecord) -> None:`  - Write run state to its designated JSON file (new structured path or legacy fallback).
- control_plane.jobs:JobManager.get_run  src/control_plane/jobs.py:204  `def get_run(self, run_id: str) -> RunRecord | None:`
TRIVIAL (omitted, <= 4 lines): _env_required, ControlPlaneAPI.create_run_payload, ControlPlaneAPI.stop_payload

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.snapshot[3], control_plane.cp_types.RunRecord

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

