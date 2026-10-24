
============================== PACKET A-0098 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0098 (tier A) - root core.model_registry:RRModelRegistry.promote
- Intended behaviour (spec):
  [inout] (authority: CLAUDE.md 4 (LLM tie-breaker), F-073, F-085)
  - Live-mode code; the live rail has no production execution path yet (F-073).
  - The canonical FeatureStore ingestion boundary must run on every live bar and fail closed (F-085).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): RRModelRegistry.promote -> _file_lock -> ReconnectPolicy.sleep [i] -> RRModelRegistry._save
- Called from: core.model_registry:GaussianModelRegistry.promote_gaussian, core.model_registry:ModelRegistry.try_promote, core.model_registry:RRModelRegistry.register_dataset, core.model_registry:RRModelRegistry.register_model, core.model_registry:TradeNetRegistry.promote
KNOWN (already recorded - do NOT re-report these):
- F-060: The live Gaussian channel is an UNPARAMETERIZED kernel that degenerates to a near-CONSTANT — the deferred FM-031 scale defect, consumed

CODE (only these functions are under review; STUBS are context only)
### core.model_registry:RRModelRegistry.promote  (src/core/model_registry.py:1041-1053)
 1041|     def promote(self, version: str) -> tuple[bool, str]:
 1042|         lock_path = self.reg_path.with_suffix(".lock")
 1043|         with _PROMOTE_LOCK, _file_lock(lock_path):
 1044|             reg = self._load()
 1045|             if version not in reg:
 1046|                 return False, f"RR version {version} not in registry"
 1047|             for k in reg:
 1048|                 reg[k]["active"] = False
 1049|             reg[version]["active"] = True
 1050|             self._save(reg)
 1051|             reason = f"RR promoted: {version}"
 1052|             log.info(reason)
 1053|             return True, reason

### core.model_registry:_file_lock  (src/core/model_registry.py:51-83)
   51| def _file_lock(lock_path: Path, timeout: float = 5.0):
   52|     """
   53|     Cross-process exclusive lock via O_CREAT|O_EXCL atomic file creation.
   54| 
   55|     Raises TimeoutError if the lock cannot be acquired within `timeout` seconds.
   56|     Safe on both POSIX and Windows (same-drive rename semantics apply).
   57|     """
   58|     deadline = time.monotonic() + timeout
   59|     fd = None
   60|     while True:
   61|         try:
   62|             fd = os.open(str(lock_path), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
   63|             os.write(fd, str(os.getpid()).encode())
   64|             break
   65|         except FileExistsError:
   66|             if time.monotonic() > deadline:
   67|                 raise TimeoutError(
   68|                     f"ModelRegistry: could not acquire lock {lock_path} "
   69|                     f"within {timeout}s. Another process may be promoting."
   70|                 )
   71|             time.sleep(0.05)
   72|     try:
   73|         yield
   74|     finally:
   75|         if fd is not None:
   76|             try:
   77|                 os.close(fd)
   78|             except OSError:
   79|                 pass
   80|         try:
   81|             lock_path.unlink()
   82|         except FileNotFoundError:
   83|             pass

### inout.live_rail.resilience:ReconnectPolicy.sleep  (src/inout/live_rail/resilience.py:21-30)
   21|     async def sleep(self, attempt: int) -> None:
   22|         if attempt >= self.max_attempts:
   23|             raise RuntimeError(
   24|                 f"ReconnectPolicy: attempt {attempt} >= max_attempts={self.max_attempts} "
   25|                 "— fail-closed (do not invent ticks, do not place orders)"
   26|             )
   27|         delay = min(self.max_delay_s, self.base_delay_s * (2 ** attempt))
   28|         delay = delay * (0.5 + random.random())
   29|         logger.warning("LIVE_RAIL: reconnect sleep %.2fs (attempt=%d)", delay, attempt)
   30|         await asyncio.sleep(delay)
STUBS (callees outside this flow - signature + first docstring line only)
- core.model_registry:RRModelRegistry._load  src/core/model_registry.py:970  `def _load(self) -> dict:`
- core.model_registry:_assert_single_active  src/core/model_registry.py:98  `def _assert_single_active(reg: dict, active_key: str = "promoted") -> None:`  - GOV-3 invariant: at most one entry may have active_key=True.
- core.model_registry:_save_atomic  src/core/model_registry.py:86  `def _save_atomic(path: Path, data: dict) -> None:`  - Atomic JSON write: serialise to a .tmp sibling then os.replace().
TRIVIAL (omitted, <= 4 lines): RRModelRegistry._save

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


============================== PACKET A-0099 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0099 (tier A) - root core.model_registry:RRModelRegistry.get_active
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): RRModelRegistry.get_active -> RRModelRegistry._load -> RRModelRegistry.get_active_entry [i] -> RRModelRegistry.list_versions [i] -> TradeNetRegistry.__init__ [i] -> TradeNetRegistry.register [i] -> TradeNetRegistry._save -> _assert_single_active_per_instrument
- Called from: core.model_registry:GaussianModelRegistry._save, core.model_registry:RRModelRegistry.promote, core.model_registry:RRModelRegistry.register_dataset, core.model_registry:RRModelRegistry.register_model, core.model_registry:TradeNetRegistry.promote
KNOWN (already recorded - do NOT re-report these):
- F-060: The live Gaussian channel is an UNPARAMETERIZED kernel that degenerates to a near-CONSTANT — the deferred FM-031 scale defect, consumed

CODE (only these functions are under review; STUBS are context only)
### core.model_registry:RRModelRegistry.get_active  (src/core/model_registry.py:1055-1060)
 1055|     def get_active(self) -> Optional[str]:
 1056|         reg = self._load()
 1057|         for v, entry in reg.items():
 1058|             if entry.get("active", False):
 1059|                 return v
 1060|         return None

### core.model_registry:RRModelRegistry._load  (src/core/model_registry.py:970-977)
  970|     def _load(self) -> dict:
  971|         if not self.reg_path.exists():
  972|             return {}
  973|         try:
  974|             return json.loads(self.reg_path.read_text(encoding="utf-8"))
  975|         except Exception as e:
  976|             log.warning("RRModelRegistry load failed: %s", e)
  977|             return {}

### core.model_registry:RRModelRegistry.get_active_entry  (src/core/model_registry.py:1062-1070)
 1062|     def get_active_entry(self) -> Optional[dict]:
 1063|         reg = self._load()
 1064|         for entry in reg.values():
 1065|             # Gap-7 fix: skip orphan entries where model_file was never written.
 1066|             # These arise when a dataset is built but training never completes.
 1067|             # Returning such an entry would cause TypeError on open(model_file).
 1068|             if entry.get("active", False) and entry.get("model_file") is not None:
 1069|                 return entry
 1070|         return None

### core.model_registry:TradeNetRegistry.register  (src/core/model_registry.py:1142-1168)
 1142|     def register(
 1143|         self,
 1144|         version: str,
 1145|         model_file: str,
 1146|         metrics: dict,
 1147|         instrument: Optional[str] = None,
 1148|         run_id: Optional[str] = None,
 1149|     ) -> dict:
 1150|         reg = self._load()
 1151|         if version in reg:
 1152|             log.warning("TradeNet version %s already registered — skipping", version)
 1153|             return reg[version]
 1154|         entry = {
 1155|             "version":    version,
 1156|             "model_file": model_file,
 1157|             "metrics":    metrics,
 1158|             "trained_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
 1159|             "active":     False,
 1160|         }
 1161|         if instrument:
 1162|             entry["instrument"] = instrument
 1163|         if run_id:
 1164|             entry["run_id"] = run_id
 1165|         reg[version] = entry
 1166|         self._save(reg)
 1167|         log.info("TradeNetRegistry | registered %s", version)
 1168|         return entry

### core.model_registry:_assert_single_active_per_instrument  (src/core/model_registry.py:349-363)
  349| def _assert_single_active_per_instrument(reg: dict) -> None:
  350|     """At most one entry per instrument may have active=True."""
  351|     by_inst: dict = {}
  352|     for k, v in reg.items():
  353|         if _is_meta_key(k) or not isinstance(v, dict):
  354|             continue
  355|         if v.get("active", False):
  356|             inst = v.get("instrument", "_unknown")
  357|             by_inst.setdefault(inst, []).append(k)
  358|     for inst, versions in by_inst.items():
  359|         if len(versions) > 1:
  360|             raise RuntimeError(
  361|                 f"GOV-3 violation: instrument {inst!r} has multiple "
  362|                 f"active versions {versions}. Write aborted."
  363|             )
STUBS (callees outside this flow - signature + first docstring line only)
- core.model_registry:TradeNetRegistry._load  src/core/model_registry.py:1128  `def _load(self) -> dict:`
- core.model_registry:_save_atomic  src/core/model_registry.py:86  `def _save_atomic(path: Path, data: dict) -> None:`  - Atomic JSON write: serialise to a .tmp sibling then os.replace().
- core.model_registry:_is_meta_key  src/core/model_registry.py:344  `def _is_meta_key(k: str) -> bool:`
TRIVIAL (omitted, <= 4 lines): RRModelRegistry.list_versions, TradeNetRegistry.__init__, TradeNetRegistry._save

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


============================== PACKET A-0100 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0100 (tier A) - root core.model_registry:TradeNetRegistry.get_active
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): TradeNetRegistry.get_active -> TradeNetRegistry._load -> _migrate_tradenet_registry -> TradeNetRegistry.get_active_entry [i] -> TradeNetRegistry.get_active_version -> TradeNetRegistry.list_versions [i] -> register [i]
- Called from: core.model_registry:TradeNetRegistry.promote, core.model_registry:TradeNetRegistry.register, core.model_registry:TradeNetRegistry.rollback_tradenet
KNOWN (already recorded - do NOT re-report these):
- F-060: The live Gaussian channel is an UNPARAMETERIZED kernel that degenerates to a near-CONSTANT — the deferred FM-031 scale defect, consumed

CODE (only these functions are under review; STUBS are context only)
### core.model_registry:TradeNetRegistry.get_active  (src/core/model_registry.py:1267-1279)
 1267|     def get_active(self) -> Optional[str]:
 1268|         """Legacy: returns active version for any instrument (first match in __active__).
 1269|         Prefer get_active_version(instrument) for new callers."""
 1270|         reg = self._load()
 1271|         active_map = reg.get(_ACTIVE_MAP_KEY, {})
 1272|         if active_map:
 1273|             return next(iter(active_map.values()))
 1274|         for v, entry in reg.items():
 1275|             if _is_meta_key(v) or not isinstance(entry, dict):
 1276|                 continue
 1277|             if entry.get("active", False):
 1278|                 return v
 1279|         return None

### core.model_registry:TradeNetRegistry._load  (src/core/model_registry.py:1128-1136)
 1128|     def _load(self) -> dict:
 1129|         if not self.reg_path.exists():
 1130|             return {}
 1131|         try:
 1132|             raw = json.loads(self.reg_path.read_text(encoding="utf-8"))
 1133|             return _migrate_tradenet_registry(raw)
 1134|         except Exception as e:
 1135|             log.warning("TradeNetRegistry load failed: %s", e)
 1136|             return {}

### core.model_registry:_migrate_tradenet_registry  (src/core/model_registry.py:1081-1111)
 1081| def _migrate_tradenet_registry(reg: dict) -> dict:
 1082|     """Populate __active__ map from entry-level active flags on first load.
 1083|     Idempotent — safe to call on every load."""
 1084|     if not isinstance(reg, dict) or _ACTIVE_MAP_KEY in reg:
 1085|         return reg
 1086|     active_map: dict = {}
 1087|     for k, v in reg.items():
 1088|         if _is_meta_key(k) or not isinstance(v, dict):
 1089|             continue
 1090|         if v.get("active", False):
 1091|             inst = v.get("instrument")
 1092|             if inst:
 1093|                 active_map[inst] = k
 1094|             else:
 1095|                 log.warning(
 1096|                     "TradeNet migration: version %s is active but has no "
 1097|                     "instrument field — skipping in __active__ map", k
 1098|                 )
 1099|     reg[_ACTIVE_MAP_KEY] = active_map
 1100|     try:
 1101|         from utils.integrity_events import emit_integrity_event
 1102|         emit_integrity_event(
 1103|             "TRADENET_REGISTRY_MIGRATED", "INFO", "model_registry",
 1104|             {
 1105|                 "active_map": active_map,
 1106|                 "n_versions": sum(1 for k in reg if not _is_meta_key(k)),
 1107|             },
 1108|         )
 1109|     except Exception:
 1110|         pass
 1111|     return reg

### core.model_registry:TradeNetRegistry.get_active_entry  (src/core/model_registry.py:1295-1306)
 1295|     def get_active_entry(self, instrument: Optional[str] = None) -> Optional[dict]:
 1296|         reg = self._load()
 1297|         if instrument:
 1298|             v = self.get_active_version(instrument)
 1299|             return reg.get(v) if v else None
 1300|         # Legacy: first active entry
 1301|         for k, entry in reg.items():
 1302|             if _is_meta_key(k) or not isinstance(entry, dict):
 1303|                 continue
 1304|             if entry.get("active", False):
 1305|                 return entry
 1306|         return None

### core.model_registry:TradeNetRegistry.get_active_version  (src/core/model_registry.py:1281-1293)
 1281|     def get_active_version(self, instrument: str) -> Optional[str]:
 1282|         reg = self._load()
 1283|         active_map = reg.get(_ACTIVE_MAP_KEY, {})
 1284|         v = active_map.get(instrument)
 1285|         if v:
 1286|             return v
 1287|         # Legacy fallback: scan entries
 1288|         for k, entry in reg.items():
 1289|             if _is_meta_key(k) or not isinstance(entry, dict):
 1290|                 continue
 1291|             if entry.get("active") and entry.get("instrument") == instrument:
 1292|                 return k
 1293|         return None

### core.model_registry:TradeNetRegistry.list_versions  (src/core/model_registry.py:1325-1331)
 1325|     def list_versions(self) -> list[dict]:
 1326|         reg = self._load()
 1327|         return sorted(
 1328|             [v for k, v in reg.items() if not _is_meta_key(k) and isinstance(v, dict)],
 1329|             key=lambda x: x.get("trained_at", ""),
 1330|             reverse=True,
 1331|         )
STUBS (callees outside this flow - signature + first docstring line only)
- core.model_registry:_is_meta_key  src/core/model_registry.py:344  `def _is_meta_key(k: str) -> bool:`
- utils.integrity_events:emit_integrity_event  src/utils/integrity_events.py:50  `def emit_integrity_event(`  - Append one integrity event to logs/integrity_events.jsonl.
TRIVIAL (omitted, <= 4 lines): register

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.register[4]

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


============================== PACKET A-0101 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0101 (tier A) - root core.model_registry:try_promote
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): try_promote -> ModelRegistry.try_promote [i] -> print_leaderboard [i] -> ModelRegistry.print_leaderboard [i] -> ModelRegistry.list_all -> ModelRegistry.get_active -> register_gaussian [i] -> GaussianModelRegistry.register_gaussian [i]
- Called from: scripts.training.phase5_calibration:main, scripts.training.train_gaussian_xauusd:main, training.train_pipeline:run_gaussian_update
KNOWN (already recorded - do NOT re-report these):
- F-060: The live Gaussian channel is an UNPARAMETERIZED kernel that degenerates to a near-CONSTANT — the deferred FM-031 scale defect, consumed

CODE (only these functions are under review; STUBS are context only)
### core.model_registry:ModelRegistry.try_promote  (src/core/model_registry.py:198-262)
  198|     def try_promote(self, model_name: str) -> tuple[bool, str]:
  199|         """
  200|         Promote model_name to active if it beats current best by PROMOTION_MARGIN.
  201| 
  202|         Atomicity guarantees (GOV-3):
  203|           - In-process: guarded by _PROMOTE_LOCK (threading.RLock)
  204|           - Cross-process: guarded by a .lock file (O_CREAT|O_EXCL)
  205|           - Write: _save_atomic() writes to .tmp then os.replace() — no partial writes
  206|           - GOV-3 guard: _assert_single_active() fires before any disk write
  207|           - active.txt written AFTER the registry is safely on disk; get_active()
  208|             falls back to scanning promoted=True in registry if the file is stale.
  209| 
  210|         Returns (promoted: bool, reason: str)
  211|         """
  212|         lock_path = self.reg_path.with_suffix(".lock")
  213|         with _PROMOTE_LOCK, _file_lock(lock_path):
  214|             reg = self._load()
  215| 
  216|             if model_name not in reg:
  217|                 return False, f"{model_name} not in registry"
  218| 
  219|             new_score = reg[model_name]["composite_score"]
  220| 
  221|             # Derive current active from registry (promoted flag) — canonical truth.
  222|             # This avoids a TOCTOU race between get_active() and the write below.
  223|             promoted_names = [k for k, v in reg.items() if v.get("promoted", False)]
  224|             current_name   = promoted_names[0] if promoted_names else None
  225|             current_score  = reg[current_name]["composite_score"] if current_name else 0.0
  226| 
  227|             if new_score > current_score + self._promotion_margin:
  228|                 # Demote old, promote new — all in-memory before any write
  229|                 if current_name and current_name in reg:
  230|                     reg[current_name]["promoted"] = False
  231|                 reg[model_name]["promoted"] = True
  232| 
  233|                 # Single atomic write — GOV-3 guard inside _save()
  234|                 self._save(reg)
  235| 
  236|                 # active.txt is a convenience cache; written after registry is safe.
  237|                 # If this write fails, get_active() falls back to the registry scan.
  238|                 try:
  239|                     self.act_path.write_text(model_name, encoding="utf-8")
  240|                 except OSError as e:
  241|                     log.warning(
  242|                         "try_promote: registry updated but active.txt write failed (%s). "
  243|                         "get_active() will fall back to registry scan.", e
  244|                     )
  245| 
  246|                 reason = (
  247|                     f"promoted {model_name} (score={new_score:.4f}) "
  248|                     f"over {current_name or 'none'} (score={current_score:.4f}) "
  249|                     f"Δ={new_score - current_score:+.4f}"
  250|                 )
  251|                 log.info(reason)
  252|                 print(f"\n  ✅ PROMOTED: {reason}\n")
  253|                 return True, reason
  254|             else:
  255|                 reason = (
  256|                     f"not promoted: {model_name} score={new_score:.4f} "
  257|                     f"vs active={current_score:.4f} "
  258|                     f"Δ={new_score - current_score:+.4f} < margin={self._promotion_margin}"
  259|                 )
  260|                 log.info(reason)
  261|                 print(f"\n  ⚠  NOT PROMOTED: {reason}\n")
  262|                 return False, reason

### core.model_registry:ModelRegistry.print_leaderboard  (src/core/model_registry.py:320-334)
  320|     def print_leaderboard(self, n: int = 10) -> None:
  321|         entries = self.list_all()[:n]
  322|         active  = self.get_active()
  323|         print(f"\n  {'─'*60}")
  324|         print(f"  Model Leaderboard (top {n})")
  325|         print(f"  {'─'*60}")
  326|         print(f"  {'Name':<30} {'Score':>7}  {'Acc':>6}  {'Active'}")
  327|         print(f"  {'─'*60}")
  328|         for e in entries:
  329|             flag = " ← ACTIVE" if e["name"] == active else ""
  330|             print(
  331|                 f"  {e['name']:<30} {e['composite_score']:>7.4f}  "
  332|                 f"{e['accuracy']:>6.4f}  {flag}"
  333|             )
  334|         print(f"  {'─'*60}\n")

### core.model_registry:ModelRegistry.get_active  (src/core/model_registry.py:266-306)
  266|     def get_active(self) -> Optional[str]:
  267|         """
  268|         Return name of the currently active model, or None.
  269| 
  270|         Primary source: active.txt (fast path).
  271|         Fallback: scan registry for promoted=True (used when active.txt is stale
  272|         or missing after a crash between the registry write and active.txt write).
  273|         If active.txt names a model not in the registry, fallback is used and
  274|         active.txt is repaired.
  275|         """
  276|         reg = self._load()
  277|         name: Optional[str] = None
  278| 
  279|         if self.act_path.exists():
  280|             candidate = self.act_path.read_text(encoding="utf-8").strip()
  281|             if candidate and candidate in reg and reg[candidate].get("promoted", False):
  282|                 return candidate
  283|             # active.txt stale or inconsistent — fall through to registry scan
  284|             if candidate:
  285|                 log.warning(
  286|                     "get_active: active.txt names '%s' but registry shows it as "
  287|                     "not promoted. Falling back to registry scan.", candidate
  288|                 )
  289| 
  290|         # Fallback: find promoted=True in registry
  291|         promoted = [k for k, v in reg.items() if v.get("promoted", False)]
  292|         if len(promoted) == 1:
  293|             name = promoted[0]
  294|             # Repair active.txt
  295|             try:
  296|                 self.act_path.write_text(name, encoding="utf-8")
  297|             except OSError:
  298|                 pass
  299|             return name
  300|         if len(promoted) > 1:
  301|             log.error(
  302|                 "get_active: GOV-3 violation detected in registry — "
  303|                 "multiple promoted models: %s. Returning first.", promoted
  304|             )
  305|             return promoted[0]
  306|         return None

### core.model_registry:GaussianModelRegistry.register_gaussian  (src/core/model_registry.py:434-477)
  434|     def register_gaussian(
  435|         self,
  436|         version: str,
  437|         model_file: str,
  438|         feature_schema: list,
  439|         metrics: dict,
  440|         instrument: Optional[str] = None,
  441|         run_id: Optional[str] = None,
  442|     ) -> dict:
  443|         reg = self._load()
  444|         if version in reg:
  445|             log.warning(f"Version {version} already exists — not overwriting")
  446|             return reg[version]
  447| 
  448|         expected_schema_version = schema_for_model("gaussian").version
  449| 
  450|         entry = {
  451|             "version":        version,
  452|             "model_file":     model_file,
  453|             "feature_schema": feature_schema,
  454|             # PATCH v3: embed schema version in every registry entry
  455|             # Prevents stale models from being loaded after a schema bump.
  456|             "schema_version": expected_schema_version,
  457|             "metrics": {
  458|                 "corr_expected_rr":  metrics.get("corr_expected_rr",  0.0),
  459|                 "calibration_error": metrics.get("calibration_error", 1.0),
  460|                 "n_train":           metrics.get("n_train",           0),
  461|                 "n_val":             metrics.get("n_val",             0),
  462|             },
  463|             "trained_at": metrics.get("trained_at", time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())),
  464|             "active":     False,
  465|         }
  466|         if instrument:
  467|             entry["instrument"] = instrument
  468|         if run_id:
  469|             entry["run_id"] = run_id
  470|         reg[version] = entry
  471|         self._save(reg)
  472|         log.info(
  473|             f"GaussianRegistry | registered {version} "
  474|             f"corr={entry['metrics']['corr_expected_rr']:+.4f} "
  475|             f"cal={entry['metrics']['calibration_error']:.4f}"
  476|         )
  477|         return entry
STUBS (callees outside this flow - signature + first docstring line only)
- core.model_registry:_file_lock  src/core/model_registry.py:51  `def _file_lock(lock_path: Path, timeout: float = 5.0):`  - Cross-process exclusive lock via O_CREAT|O_EXCL atomic file creation.
- core.model_registry:ModelRegistry._load  src/core/model_registry.py:158  `def _load(self) -> dict[str, dict]:`
- core.model_registry:ModelRegistry._save  src/core/model_registry.py:167  `def _save(self, reg: dict) -> None:`
- core.model_registry:GaussianModelRegistry._load  src/core/model_registry.py:419  `def _load(self) -> dict:`
- features.feature_schema:schema_for_model  src/features/feature_schema.py:425  `def schema_for_model(model_type: str):`  - Return the SchemaObject for a given model type.
- core.model_registry:GaussianModelRegistry._save  src/core/model_registry.py:429  `def _save(self, reg: dict) -> None:`
TRIVIAL (omitted, <= 4 lines): try_promote, print_leaderboard, ModelRegistry.list_all, register_gaussian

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


============================== PACKET A-0102 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0102 (tier A) - root core.model_registry:promote_gaussian
- Intended behaviour (spec):
  [features] (authority: CLAUDE.md 4 (no lookahead; schema hash is load-bearing), F-029, F-051, F-061, F-107, F-118)
  - Features must be point-in-time (no future bars); centered swings are known non-PIT (F-051).
  - Canonical vector order/length is pinned by the schema hash; a change requires re-baselining.
  - `atr` is close-relative; price-unit ATR is atr*close. Names must match their values (F-107).
  - Pattern/geometry quantities have ONE producer (candle_math / derived_math); local re-derivations are defects (F-046, F-047).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): promote_gaussian -> GaussianModelRegistry.promote_gaussian [i] -> schema_for_model -> GaussianModelRegistry._save
- Called from: core.model_registry:GaussianModelRegistry.register_gaussian, core.model_registry:GaussianModelRegistry.rollback_gaussian, features.feature_schema:assert_schema_version, scripts.auto_train_from_opportunities:_maybe_promote, scripts.training.phase5_calibration:main
KNOWN (already recorded - do NOT re-report these):
- F-060: The live Gaussian channel is an UNPARAMETERIZED kernel that degenerates to a near-CONSTANT — the deferred FM-031 scale defect, consumed
- F-076: 9 SMC primitives (order block, FVG, breaker, mitigation, PDH/PDL, EQH/EQL, CHoCH) are now canonical features — schema 39→48 (v4.0→v5.0), all
- F-112: The sweep feature slots test only the latest swing level and never consume it; the MKT-E01 contract sweeps any ACTIVE level once — conformin
- F-116: S5 and S6 have read a different vocabulary/scale than the columns they load since their first commit — consumer-contract defects, not regres

CODE (only these functions are under review; STUBS are context only)
### core.model_registry:promote_gaussian  (src/core/model_registry.py:1369-1378)
 1369| def promote_gaussian(
 1370|     version: str,
 1371|     *,
 1372|     instrument: Optional[str] = None,
 1373|     force: bool = False,
 1374|     max_regression: float = 0.01,
 1375| ) -> tuple[bool, str]:
 1376|     return _gaussian_registry.promote_gaussian(
 1377|         version, instrument=instrument, force=force, max_regression=max_regression
 1378|     )

### core.model_registry:GaussianModelRegistry.promote_gaussian  (src/core/model_registry.py:479-635)
  479|     def promote_gaussian(
  480|         self,
  481|         version: str,
  482|         *,
  483|         instrument: Optional[str] = None,
  484|         force: bool = False,
  485|         max_regression: float = 0.01,
  486|     ) -> tuple[bool, str]:
  487|         """
  488|         Promote a Gaussian version to active for a given instrument.
  489| 
  490|         Active pointer lives in reg["__active__"][instrument]. Promotion only
  491|         affects the named instrument; other instruments' active versions are
  492|         untouched.
  493| 
  494|         FIX 3: Compares against current active model metrics for the SAME
  495|         instrument. Blocks promotion if new model regresses by more than
  496|         max_regression on corr_expected_rr (unless force=True).
  497| 
  498|         Parameters
  499|         ----------
  500|         version        : version to promote
  501|         instrument     : target instrument; if None, derived from reg[version]["instrument"]
  502|         force          : bypass performance comparison (use for first deploy or testing)
  503|         max_regression : max allowed corr decrease vs current active (default 0.01 = 1%)
  504|         """
  505|         lock_path = self.reg_path.with_suffix(".lock")
  506|         with _PROMOTE_LOCK, _file_lock(lock_path):
  507|             reg = self._load()
  508|             if version not in reg:
  509|                 return False, f"Version {version} not in Gaussian registry"
  510| 
  511|             # PATCH v3: block promotion if model was trained with a different schema version
  512|             expected_schema_version = schema_for_model("gaussian").version
  513|             entry_schema_version = reg[version].get("schema_version")
  514|             if entry_schema_version and entry_schema_version != expected_schema_version:
  515|                 reason = (
  516|                     f"Gaussian promotion BLOCKED (PATCH v3 schema mismatch): {version} "
  517|                     f"was trained with schema version '{entry_schema_version}' but "
  518|                     f"current schema is '{expected_schema_version}'. Re-train before promoting."
  519|                 )
  520|                 log.error(reason)
  521|                 return False, reason
  522| 
  523|             new_metrics = reg[version].get("metrics", {})
  524|             new_corr    = new_metrics.get("corr_expected_rr", 0.0)
  525|             new_cal     = new_metrics.get("calibration_error", 1.0)
  526| 
  527|             # GAP-3 fix: absolute quality floor — blocks ALL promotions when corr < 0.
  528|             # A negative-corr model performs worse than random; never deploy regardless
  529|             # of force=True, first-deployment path, or regression-guard bypass.
  530|             if new_corr < 0.0:
  531|                 reason = (
  532|                     f"Gaussian promotion BLOCKED (GAP-3 absolute floor): {version} "
  533|                     f"corr={new_corr:+.4f} < 0.0 — model degrades performance. "
  534|                     f"Re-train with corrected data or features. "
  535|                     f"force=True does NOT bypass this guard."
  536|                 )
  537|                 log.error(reason)
  538|                 return False, reason
  539| 
  540|             # Resolve instrument target — explicit arg wins; else derive from entry;
  541|             # else fall back to a "_default" bucket so legacy callers that never set
  542|             # an instrument continue to work. Misuse is audited so call sites can be
  543|             # found and updated.
  544|             if instrument is None:
  545|                 instrument = reg[version].get("instrument")
  546|                 if instrument:
  547|                     try:
  548|                         from utils.integrity_events import emit_integrity_event
  549|                         emit_integrity_event(
  550|                             "GAUSSIAN_PROMOTE_INSTRUMENT_INFERRED", "INFO", "model_registry",
  551|                             {"version": version, "instrument": instrument},
  552|                         )
  553|                     except Exception:
  554|                         pass
  555|             if not instrument:
  556|                 instrument = "_default"
  557|                 try:
  558|                     from utils.integrity_events import emit_integrity_event
  559|                     emit_integrity_event(
  560|                         "GAUSSIAN_PROMOTE_INSTRUMENT_MISSING", "WARNING", "model_registry",
  561|                         {"version": version,
  562|                          "note": "no instrument arg passed and entry has no 'instrument' field — "
  563|                                  "promoted into '_default' bucket. Update caller to pass instrument=."},
  564|                     )
  565|                 except Exception:
  566|                     pass
  567| 
  568|             # Per-instrument active pointer — __active__ map is source of truth.
  569|             active_map = reg.setdefault(_ACTIVE_MAP_KEY, {})
  570|             current_active = active_map.get(instrument)
  571| 
  572|             # Legacy fallback: if map is empty for this instrument, scan entries
  573|             # (covers freshly-migrated registries where the map was just built).
  574|             if current_active is None:
  575|                 for k, v in reg.items():
  576|                     if _is_meta_key(k) or not isinstance(v, dict):
  577|                         continue
  578|                     if v.get("active") and v.get("instrument") == instrument:
  579|                         current_active = k
  580|                         break
  581| 
  582|             # First deployment for this instrument — no comparison needed
  583|             if current_active is None:
  584|                 reg[version]["active"] = True
  585|                 active_map[instrument] = version
  586|                 reg[_ACTIVE_MAP_KEY] = active_map
  587|                 self._save(reg)
  588|                 reason = (
  589|                     f"First Gaussian deployment for {instrument}: {version} "
  590|                     f"(corr={new_corr:+.4f})"
  591|                 )
  592|                 log.info(reason)
  593|                 return True, reason
  594| 
  595|             if current_active not in reg:
  596|                 reg[version]["active"] = True
  597|                 active_map[instrument] = version
  598|                 reg[_ACTIVE_MAP_KEY] = active_map
  599|                 self._save(reg)
  600|                 reason = (
  601|                     f"Promoted Gaussian {version} for {instrument} "
  602|                     f"(current active not found in registry)"
  603|                 )
  604|                 log.info(reason)
  605|                 return True, reason
  606| 
  607|             cur_metrics = reg[current_active].get("metrics", {})
  608|             cur_corr    = cur_metrics.get("corr_expected_rr", 0.0)
  609|             cur_cal     = cur_metrics.get("calibration_error", 1.0)
  610| 
  611|             if not force:
  612|                 if new_corr < cur_corr - max_regression:
  613|                     reason = (
  614|                         f"Gaussian promotion BLOCKED (FIX3): {version} corr={new_corr:+.4f} "
  615|                         f"< current {current_active} corr={cur_corr:+.4f} - {max_regression} "
  616|                         f"(regression={cur_corr - new_corr:.4f} > max_regression={max_regression}). "
  617|                         f"Use force=True to override."
  618|                     )
  619|                     log.warning(reason)
  620|                     return False, reason
  621| 
  622|             # Deactivate current for THIS instrument only; activate new.
  623|             reg[current_active]["active"] = False
  624|             reg[version]["active"] = True
  625|             active_map[instrument] = version
  626|             reg[_ACTIVE_MAP_KEY] = active_map
  627|             # Single atomic write; per-instrument GOV-3 guard inside _save()
  628|             self._save(reg)
  629|             reason = (
  630|                 f"Promoted Gaussian {version} for {instrument} "
  631|                 f"(corr={new_corr:+.4f} cal={new_cal:.4f}) "
  632|                 f"over {current_active} (corr={cur_corr:+.4f} cal={cur_cal:.4f})"
  633|             )
  634|             log.info(reason)
  635|             return True, reason

### features.feature_schema:schema_for_model  (src/features/feature_schema.py:425-441)
  425| def schema_for_model(model_type: str):
  426|     """
  427|     Return the SchemaObject for a given model type.
  428| 
  429|     Parameters
  430|     ----------
  431|     model_type : str
  432|         One of "tradenet", "gaussian".
  433| 
  434|     Raises
  435|     ------
  436|     KeyError
  437|         If model_type is not registered.
  438|     """
  439|     if model_type not in _SCHEMA_REGISTRY:
  440|         raise KeyError(f"Unknown model_type '{model_type}'. Registered: {list(_SCHEMA_REGISTRY)}")
  441|     return _SCHEMA_REGISTRY[model_type]
STUBS (callees outside this flow - signature + first docstring line only)
- core.model_registry:_file_lock  src/core/model_registry.py:51  `def _file_lock(lock_path: Path, timeout: float = 5.0):`  - Cross-process exclusive lock via O_CREAT|O_EXCL atomic file creation.
- core.model_registry:GaussianModelRegistry._load  src/core/model_registry.py:419  `def _load(self) -> dict:`
- utils.integrity_events:emit_integrity_event  src/utils/integrity_events.py:50  `def emit_integrity_event(`  - Append one integrity event to logs/integrity_events.jsonl.
- core.model_registry:_is_meta_key  src/core/model_registry.py:344  `def _is_meta_key(k: str) -> bool:`
- core.model_registry:_assert_single_active_per_instrument  src/core/model_registry.py:349  `def _assert_single_active_per_instrument(reg: dict) -> None:`  - At most one entry per instrument may have active=True.
- core.model_registry:_save_atomic  src/core/model_registry.py:86  `def _save_atomic(path: Path, data: dict) -> None:`  - Atomic JSON write: serialise to a .tmp sibling then os.replace().
TRIVIAL (omitted, <= 4 lines): GaussianModelRegistry._save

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


============================== PACKET A-0103 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0103 (tier A) - root core.model_registry:get_active_version
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): get_active_version -> rollback_gaussian [i] -> GaussianModelRegistry.rollback_gaussian [i] -> print_gaussian_leaderboard [i] -> GaussianModelRegistry.print_gaussian_leaderboard [i] -> GaussianModelRegistry.list_gaussian -> register_zone_gate [i] -> promote_zone_gate [i]
- Called from: scripts.research.discover_zones:main
KNOWN (already recorded - do NOT re-report these):
- F-060: The live Gaussian channel is an UNPARAMETERIZED kernel that degenerates to a near-CONSTANT — the deferred FM-031 scale defect, consumed

CODE (only these functions are under review; STUBS are context only)
### core.model_registry:GaussianModelRegistry.rollback_gaussian  (src/core/model_registry.py:647-665)
  647|     def rollback_gaussian(self, instrument: str) -> tuple[bool, str]:
  648|         """Promote the previous (by trained_at desc) version for the instrument.
  649|         Returns (False, "no_history") if there is no prior version to roll back to."""
  650|         reg = self._load()
  651|         active_map = reg.get(_ACTIVE_MAP_KEY, {})
  652|         current = active_map.get(instrument)
  653|         if not current:
  654|             return False, f"No active version for instrument {instrument!r}"
  655|         candidates = sorted(
  656|             [k for k, v in reg.items()
  657|              if not _is_meta_key(k) and isinstance(v, dict)
  658|              and v.get("instrument") == instrument and k != current],
  659|             key=lambda k: reg[k].get("trained_at", ""),
  660|             reverse=True,
  661|         )
  662|         if not candidates:
  663|             return False, "no_history"
  664|         previous = candidates[0]
  665|         return self.promote_gaussian(previous, instrument=instrument, force=True)

### core.model_registry:GaussianModelRegistry.print_gaussian_leaderboard  (src/core/model_registry.py:675-691)
  675|     def print_gaussian_leaderboard(self) -> None:
  676|         entries = self.list_gaussian()
  677|         active  = self.get_active_gaussian()
  678|         print(f"\n  {'─'*65}")
  679|         print(f"  Gaussian Model Leaderboard")
  680|         print(f"  {'─'*65}")
  681|         print(f"  {'Version':<30} {'Corr':>7}  {'CalErr':>7}  {'Active'}")
  682|         print(f"  {'─'*65}")
  683|         for e in entries:
  684|             flag = " ← ACTIVE" if e.get("version") == active else ""
  685|             m = e.get("metrics", {})
  686|             print(
  687|                 f"  {e['version']:<30} "
  688|                 f"{m.get('corr_expected_rr', 0):>+7.4f}  "
  689|                 f"{m.get('calibration_error', 0):>7.4f}  {flag}"
  690|             )
  691|         print(f"  {'─'*65}\n")

### core.model_registry:GaussianModelRegistry.list_gaussian  (src/core/model_registry.py:667-673)
  667|     def list_gaussian(self) -> list[dict]:
  668|         reg = self._load()
  669|         return sorted(
  670|             [v for k, v in reg.items() if not _is_meta_key(k) and isinstance(v, dict)],
  671|             key=lambda x: x.get("trained_at", ""),
  672|             reverse=True,
  673|         )

### core.model_registry:register_zone_gate  (src/core/model_registry.py:1398-1407)
 1398| def register_zone_gate(
 1399|     version: str,
 1400|     model_file: str,
 1401|     n_zones: int,
 1402|     n_clusters_requested: int,
 1403|     feature_order: list,
 1404| ) -> dict:
 1405|     return _zone_gate_registry.register(
 1406|         version, model_file, n_zones, n_clusters_requested, feature_order
 1407|     )
STUBS (callees outside this flow - signature + first docstring line only)
- core.model_registry:GaussianModelRegistry._load  src/core/model_registry.py:419  `def _load(self) -> dict:`
- core.model_registry:_is_meta_key  src/core/model_registry.py:344  `def _is_meta_key(k: str) -> bool:`
- core.model_registry:GaussianModelRegistry.promote_gaussian  src/core/model_registry.py:479  `def promote_gaussian(`  - Promote a Gaussian version to active for a given instrument.
- core.model_registry:GaussianModelRegistry.get_active_gaussian  src/core/model_registry.py:637  `def get_active_gaussian(self) -> Optional[str]:`  - Legacy: returns active version for the default instrument (EURUSD).
TRIVIAL (omitted, <= 4 lines): get_active_version, rollback_gaussian, print_gaussian_leaderboard, promote_zone_gate

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.get_active_version[2], ?.promote[3], ?.register[4]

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

