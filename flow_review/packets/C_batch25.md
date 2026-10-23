
============================== PACKET C-0229 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0229 (tier C) - root utils.pattern_hasher:encode_crt_path
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): encode_crt_path -> decode_crt_path [i] -> compute_pattern_hash [i]
- Called from: runtime.backtest_v2:BacktestRunner.run

CODE (only these functions are under review; STUBS are context only)
### utils.pattern_hasher:encode_crt_path  (src/utils/pattern_hasher.py:52-69)
   52| def encode_crt_path(path: "List[CRTTransitionEvent]") -> List[str]:
   53|     """Compress a list of CRTTransitionEvent to compact single-char codes.
   54| 
   55|     Example output: ["S", "D", "T", "X"]
   56|     Unknown state names fall back to the first character of `to_state`.
   57| 
   58|     Parameters
   59|     ----------
   60|     path    Output of `recent_transition_path(engine.state)`.
   61| 
   62|     Returns
   63|     -------
   64|     List of single-character strings, one per transition.
   65|     """
   66|     return [
   67|         _CRT_PATH_CODES.get(t.to_state, t.to_state[:1] if t.to_state else "?")
   68|         for t in path
   69|     ]

### utils.pattern_hasher:decode_crt_path  (src/utils/pattern_hasher.py:72-80)
   72| def decode_crt_path(codes: List[str]) -> List[str]:
   73|     """Expand compact char codes back to full state names.
   74| 
   75|     Example input:  ["S", "D", "T", "X"]
   76|     Example output: ["SWEEP", "DISPLACEMENT", "RETEST", "EXECUTION"]
   77| 
   78|     Unknown codes are returned unchanged.
   79|     """
   80|     return [_CRT_PATH_DECODE.get(c, c) for c in codes]

### utils.pattern_hasher:compute_pattern_hash  (src/utils/pattern_hasher.py:87-126)
   87| def compute_pattern_hash(
   88|     features: dict,
   89|     sweep_type: Optional[str] = None,
   90| ) -> str:
   91|     """Stable SHA-256[:16] fingerprint from CRT decision inputs at RETEST.
   92| 
   93|     Design choices
   94|     --------------
   95|     - `regime` is included so the same geometric setup in TRENDING vs RANGING
   96|       is treated as distinct populations in the expectancy table.
   97|     - `pattern_schema: "v1"` is a version stamp — future field additions will
   98|       not corrupt existing cluster memberships (bump to "v2" when fields change).
   99|     - Fields are rounded to reduce hash churn from floating-point noise.
  100|     - `sort_keys=True` ensures deterministic JSON serialisation.
  101| 
  102|     Parameters
  103|     ----------
  104|     features    Feature dict at RETEST time (subset of CANONICAL_FEATURES).
  105|                 Missing keys fall back to safe defaults — backward compatible.
  106|     sweep_type  Optional sweep type string ("TYPE-A" | "TYPE-B" | ...).
  107|                 If None, falls back to `features.get("sweep_type", "")`.
  108| 
  109|     Returns
  110|     -------
  111|     16-character lowercase hex string (64-bit collision resistance).
  112|     """
  113|     _sweep = sweep_type or str(features.get("sweep_type") or "")
  114|     key_fields = {
  115|         "pattern_schema": "v1",
  116|         "body_ratio":     round(float(features.get("body_ratio",    0.0)), 2),
  117|         "retest_depth":   round(float(features.get("retest_depth",  0.0)), 2),
  118|         "disp_strength":  round(float(features.get("disp_strength", 0.0)), 1),
  119|         "session":        str(features.get("session",    "UNKNOWN")),
  120|         "sweep_type":     _sweep,
  121|         "double_sweep":   bool(features.get("double_sweep", False)),
  122|         "regime":         str(features.get("_regime",    "UNKNOWN")),
  123|     }
  124|     return hashlib.sha256(
  125|         json.dumps(key_fields, sort_keys=True).encode()
  126|     ).hexdigest()[:16]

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


============================== PACKET C-0232 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0232 (tier C) - root utils.run_id_last_ran:record_run_last_ran
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): record_run_last_ran -> _utc_now_iso -> get_run_last_ran [i]
- Called from: runtime.backtest_v2:BacktestRunner.run, scripts.research.opportunity_scanner:main, scripts.research.opportunity_scanner:scan

CODE (only these functions are under review; STUBS are context only)
### utils.run_id_last_ran:record_run_last_ran  (src/utils/run_id_last_ran.py:30-78)
   30| def record_run_last_ran(
   31|     run_id: str,
   32|     *,
   33|     when: Optional[str] = None,
   34|     source: str = "",
   35|     instrument: str = "",
   36|     artifact_path: str = "",
   37|     started_at: Optional[str] = None,
   38| ) -> Optional[dict[str, Any]]:
   39|     """Upsert last_ran_at for run_id. Returns the updated record, or None on failure."""
   40|     rid = (run_id or "").strip()
   41|     if not rid:
   42|         return None
   43|     ts = (when or _utc_now_iso()).strip()
   44|     rec = {
   45|         "run_id": rid,
   46|         "last_ran_at": ts,
   47|         "source": (source or "").strip() or None,
   48|         "instrument": (instrument or "").strip() or None,
   49|         "artifact_path": (artifact_path or "").strip() or None,
   50|         "started_at": (started_at or "").strip() or None,
   51|     }
   52|     try:
   53|         _INDEX_DIR.mkdir(parents=True, exist_ok=True)
   54|         with _LOCK:
   55|             data: dict[str, Any] = {}
   56|             if _MAP_PATH.exists():
   57|                 try:
   58|                     loaded = json.loads(_MAP_PATH.read_text(encoding="utf-8"))
   59|                     if isinstance(loaded, dict):
   60|                         data = loaded
   61|                 except Exception:  # noqa: BLE001
   62|                     data = {}
   63|             prev = data.get(rid) if isinstance(data.get(rid), dict) else None
   64|             if prev and prev.get("first_ran_at"):
   65|                 rec["first_ran_at"] = prev["first_ran_at"]
   66|             else:
   67|                 rec["first_ran_at"] = (started_at or ts)
   68|             rec["ran_count"] = int((prev or {}).get("ran_count") or 0) + 1
   69|             # keep earliest started_at if previously recorded
   70|             if prev and prev.get("started_at") and not rec["started_at"]:
   71|                 rec["started_at"] = prev["started_at"]
   72|             data[rid] = rec
   73|             _MAP_PATH.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")
   74|             with _HIST_PATH.open("a", encoding="utf-8") as fh:
   75|                 fh.write(json.dumps(rec, sort_keys=True) + "\n")
   76|         return rec
   77|     except Exception:  # noqa: BLE001 — fail-open
   78|         return None

### utils.run_id_last_ran:get_run_last_ran  (src/utils/run_id_last_ran.py:81-91)
   81| def get_run_last_ran(run_id: str) -> Optional[dict[str, Any]]:
   82|     """Return the saved last-ran record for run_id, or None."""
   83|     rid = (run_id or "").strip()
   84|     if not rid or not _MAP_PATH.exists():
   85|         return None
   86|     try:
   87|         data = json.loads(_MAP_PATH.read_text(encoding="utf-8"))
   88|         rec = data.get(rid)
   89|         return rec if isinstance(rec, dict) else None
   90|     except Exception:  # noqa: BLE001
   91|         return None
TRIVIAL (omitted, <= 4 lines): _utc_now_iso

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


============================== PACKET C-0233 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0233 (tier C) - root utils.run_manifest:build_manifest
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): build_manifest -> active_version_and_hash -> _git -> write_run [i] -> read_run [i] -> run_sha256
- Called from: research.evidence.run_close_out:finalize_run, scripts.research.analyze_trace_corpus:main, scripts.research.build_trace_corpus:main, scripts.research.certify_xauusd_corpus:main, scripts.research.qualify_xauusd:main

CODE (only these functions are under review; STUBS are context only)
### utils.run_manifest:build_manifest  (src/utils/run_manifest.py:74-102)
   74| def build_manifest(**fields: Any) -> dict[str, Any]:
   75|     """Build a fully-populated manifest. Raises ManifestFieldError if any required field is absent.
   76| 
   77|     Auto-fills run_id/timestamp_utc/cwd/git_sha/branch and ACTIVE_VERSION/config_hash (unless the
   78|     caller overrides). Defaults: validation_flow_review='UNTRUSTED_RAW', dry_run=True, network='none'.
   79|     """
   80|     version, cfg_hash = active_version_and_hash()
   81|     manifest: dict[str, Any] = {
   82|         "run_id": fields.pop("run_id", None) or datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
   83|         + "-" + uuid.uuid4().hex[:8],
   84|         "timestamp_utc": fields.pop("timestamp_utc", None) or datetime.now(timezone.utc).isoformat(),
   85|         "cwd": fields.pop("cwd", None) or str(Path.cwd()),
   86|         "git_sha": fields.pop("git_sha", None) or _git("rev-parse", "HEAD"),
   87|         "branch": fields.pop("branch", None) or _git("rev-parse", "--abbrev-ref", "HEAD"),
   88|         "ACTIVE_VERSION": fields.pop("ACTIVE_VERSION", None) or version,
   89|         "config_hash": fields.pop("config_hash", None) or cfg_hash,
   90|         "network": fields.pop("network", "none"),
   91|         "dry_run": fields.pop("dry_run", True),
   92|         "validation_flow_review": fields.pop("validation_flow_review", "UNTRUSTED_RAW"),
   93|     }
   94|     manifest.update(fields)
   95| 
   96|     missing = [f for f in REQUIRED_FIELDS if f not in manifest or manifest[f] is None]
   97|     if missing:
   98|         raise ManifestFieldError(
   99|             f"run_manifest missing required field(s): {missing} — a claim without provenance "
  100|             f"cannot be built (anti-H1)."
  101|         )
  102|     return manifest

### utils.run_manifest:active_version_and_hash  (src/utils/run_manifest.py:57-71)
   57| def active_version_and_hash() -> tuple[str, str]:
   58|     """(ACTIVE_VERSION, config_hash) via optional import — fail-open to ('unknown','unknown').
   59| 
   60|     Used so fixture/synthetic runs need no live production config to build a manifest."""
   61|     try:
   62|         from config_layer.production_config import get_active_version  # optional
   63|         version = get_active_version()
   64|     except Exception:  # noqa: BLE001
   65|         return "unknown", "unknown"
   66|     try:
   67|         cfg_path = Path("configs/production") / f"{version}.json"
   68|         data = json.loads(cfg_path.read_text(encoding="utf-8"))
   69|         return version, str(data.get("config_hash", "unknown"))
   70|     except Exception:  # noqa: BLE001
   71|         return version, "unknown"

### utils.run_manifest:_git  (src/utils/run_manifest.py:49-54)
   49| def _git(*args: str) -> str:
   50|     try:
   51|         out = subprocess.run(["git", *args], capture_output=True, text=True, timeout=5)
   52|         return out.stdout.strip() or "unknown"
   53|     except Exception:  # noqa: BLE001 — provenance best-effort; never blocks a run
   54|         return "unknown"

### utils.run_manifest:write_run  (src/utils/run_manifest.py:111-121)
  111| def write_run(run_dir: Path | str, manifest: dict[str, Any],
  112|               assertions: dict[str, Any]) -> dict[str, str]:
  113|     """Write run_manifest.json + assertions.json + RUN_SHA256.txt. Returns the written paths."""
  114|     d = Path(run_dir)
  115|     d.mkdir(parents=True, exist_ok=True)
  116|     (d / _MANIFEST_NAME).write_text(json.dumps(manifest, indent=2, sort_keys=True), encoding="utf-8")
  117|     (d / _ASSERTIONS_NAME).write_text(json.dumps(assertions, indent=2, sort_keys=True), encoding="utf-8")
  118|     digest = run_sha256(manifest, assertions)
  119|     (d / _HASH_NAME).write_text(digest + "\n", encoding="utf-8")
  120|     return {"manifest": str(d / _MANIFEST_NAME), "assertions": str(d / _ASSERTIONS_NAME),
  121|             "hash": str(d / _HASH_NAME), "sha256": digest}

### utils.run_manifest:read_run  (src/utils/run_manifest.py:124-135)
  124| def read_run(run_dir: Path | str) -> dict[str, Any]:
  125|     """Read back {manifest, assertions, sha256, hash_ok}. Raises FileNotFoundError if no manifest."""
  126|     d = Path(run_dir)
  127|     mpath = d / _MANIFEST_NAME
  128|     if not mpath.exists():
  129|         raise FileNotFoundError(f"no {_MANIFEST_NAME} in {d}")
  130|     manifest = json.loads(mpath.read_text(encoding="utf-8"))
  131|     assertions = json.loads((d / _ASSERTIONS_NAME).read_text(encoding="utf-8"))
  132|     stored = (d / _HASH_NAME).read_text(encoding="utf-8").strip() if (d / _HASH_NAME).exists() else ""
  133|     computed = run_sha256(manifest, assertions)
  134|     return {"manifest": manifest, "assertions": assertions, "sha256": computed,
  135|             "hash_ok": stored == computed}
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.production_config:get_active_version  src/config_layer/production_config.py:61  `def get_active_version() -> str:`  - Read version from ACTIVE_VERSION pointer file. Raises RuntimeError if missing/empty.
TRIVIAL (omitted, <= 4 lines): run_sha256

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


============================== PACKET C-0234 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0234 (tier C) - root utils.sweep_trace_logger:SweepTraceLogger.__init__
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): SweepTraceLogger.__init__ -> SweepTraceLogger._emit_enveloped [i] -> SweepTraceLogger.close [i]
- Called from: runtime.backtest_v2:BacktestRunner.__init__, utils.sweep_trace_logger:SweepTraceLogger.emit

CODE (only these functions are under review; STUBS are context only)
### utils.sweep_trace_logger:SweepTraceLogger._emit_enveloped  (src/utils/sweep_trace_logger.py:330-346)
  330|     def _emit_enveloped(self, record: dict) -> None:
  331|         """M1 dual-write: emit the same record as an ENGINE_TELEMETRY envelope
  332|         to logs/sweep_lifecycle.jsonl. Fail-open: any error is swallowed."""
  333|         if not _SWEEP_ENVELOPE_OK:
  334|             return
  335|         try:
  336|             env = make_event_envelope(
  337|                 event_type = EventType.ENGINE_TELEMETRY.value,
  338|                 instrument = self._instrument,
  339|                 source     = "SweepTraceLogger",
  340|                 payload    = record,
  341|             )
  342|             _SWEEP_LIFECYCLE_LOG.parent.mkdir(parents=True, exist_ok=True)
  343|             with open(_SWEEP_LIFECYCLE_LOG, "a", encoding="utf-8") as fh:
  344|                 fh.write(json.dumps(env) + "\n")
  345|         except Exception as e:          # noqa: BLE001
  346|             _log.debug("SweepTraceLogger envelope emit failed: %s", e)

### utils.sweep_trace_logger:SweepTraceLogger.close  (src/utils/sweep_trace_logger.py:348-356)
  348|     def close(self) -> None:
  349|         """Explicitly flush and close the JSONL file."""
  350|         if self._fh is not None:
  351|             try:
  352|                 self._fh.flush()
  353|                 self._fh.close()
  354|             except Exception:
  355|                 pass
  356|             self._fh = None
STUBS (callees outside this flow - signature + first docstring line only)
- events.event_fabric:make_event_envelope  src/events/event_fabric.py:119  `def make_event_envelope(`  - Create a canonical event envelope.
TRIVIAL (omitted, <= 4 lines): SweepTraceLogger.__init__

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


============================== PACKET C-0235 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0235 (tier C) - root utils.sweep_trace_logger:SweepTraceLogger.emit
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): SweepTraceLogger.emit -> _close_rejection -> _cross_strength -> _penetration_score -> _sweep_quality_bucket -> _data_completeness -> _confidence_band -> SweepTraceLogger._ensure_open
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### utils.sweep_trace_logger:SweepTraceLogger.emit  (src/utils/sweep_trace_logger.py:196-328)
  196|     def emit(
  197|         self,
  198|         *,
  199|         candle_index: int,
  200|         range_high: float,
  201|         range_low: float,
  202|         candle_open: float,
  203|         candle_high: float,
  204|         candle_low: float,
  205|         candle_close: float,
  206|         cross_high: bool,
  207|         cross_low: bool,
  208|         penetration_points: float,
  209|         penetration_atr: float,
  210|         decision: str,
  211|         state_before: str,
  212|         state_after: str,
  213|         expired: bool,
  214|     ) -> None:
  215|         """Write one sweep trace record with deterministic confidence.
  216| 
  217|         All parameters are positional-keyword (follow the schema above).
  218|         ``expired`` is *always* provided even if False — no guessing.
  219| 
  220|         No new parameters needed — confidence and quality are derived.
  221|         """
  222|         # ── Derived fields ────────────────────────────────────────
  223|         close_rej = _close_rejection(
  224|             candle_high, candle_low, candle_close, cross_high, cross_low,
  225|         )
  226|         cross_str = _cross_strength(penetration_points, candle_high, candle_low)
  227|         pen_score = _penetration_score(penetration_atr)
  228|         # ── Fix: cap close_rejection — good rejection cannot rescue tiny penetration ──
  229|         close_rej = min(close_rej, pen_score * 2.0)
  230|         quality   = _sweep_quality_bucket(penetration_atr)
  231| 
  232|         # ── Data completeness and fallback penalty ────────────────
  233|         d_score, fb_penalty, _ = _data_completeness(
  234|             range_high=range_high, range_low=range_low,
  235|             candle_open=candle_open, candle_high=candle_high,
  236|             candle_low=candle_low, candle_close=candle_close,
  237|             penetration_points=penetration_points,
  238|             penetration_atr=penetration_atr,
  239|             decision=decision, state_before=state_before,
  240|             state_after=state_after, expired=expired,
  241|         )
  242| 
  243|         # ── Gap A: Product formula (signal × meta, no double-count) ──
  244|         signal_confidence = (cross_str + pen_score + close_rej) / 3.0
  245|         meta_confidence   = max(1.0 - fb_penalty, 0.0)  # metadata health
  246|         conf              = signal_confidence * meta_confidence
  247|         # ── Gap B: Expired sweeps are structurally dead → halve confidence ──
  248|         if expired:
  249|             conf *= 0.5
  250| 
  251|         # ── Gap C: confidence band ─────────────────────────────────
  252|         band = _confidence_band(conf)
  253| 
  254|         # ── Layer-0 product components (informational) ────────────
  255|         trace_integrity = 1.0  # trace is being written right now (informational only)
  256|         rule_certainty = 1.0  # sweep detection is binary, deterministic
  257|         observability  = 1.0  # emitted to JSONL
  258|         schema_validity = 1.0  # trace packet contract passed
  259|         runtime_integrity = 1.0  # no integrity events known at trace time
  260| 
  261|         # ── confidence_reason (auto-built) ────────────────────────
  262|         reasons: list[str] = []
  263|         if not expired and (cross_high or cross_low):
  264|             reasons.append("sweep_rule_triggered")
  265|         if expired:
  266|             reasons.append("sweep_expired")
  267|         if range_high != 0.0 or range_low != 0.0:
  268|             reasons.append("range_present")
  269|         if penetration_atr > 0:
  270|             reasons.append("atr_available")
  271|         reasons.append("trace_recorded")
  272| 
  273|         # ── unknowns (always warn about what's missing) ───────────
  274|         unknowns = ["no_replay_validation"]
  275|         if penetration_atr <= 0:
  276|             unknowns.append("no_atr_available")
  277| 
  278|         # ── Build record ──────────────────────────────────────────
  279|         record = {
  280|             "run_id":            self._run_id,
  281|             "instrument":        self._instrument,
  282|             "candle_index":      candle_index,
  283|             "range_high":        range_high,
  284|             "range_low":         range_low,
  285|             "candle": {
  286|                 "o": round(candle_open,  6),
  287|                 "h": round(candle_high,  6),
  288|                 "l": round(candle_low,   6),
  289|                 "c": round(candle_close, 6),
  290|             },
  291|             "cross_high":        cross_high,
  292|             "cross_low":         cross_low,
  293|             "penetration_points": round(penetration_points, 6),
  294|             "penetration_atr":   round(penetration_atr, 6),
  295|             "decision":          decision,
  296|             "state_before":      state_before,
  297|             "state_after":       state_after,
  298|             "expired":           expired,
  299|             # ── Fix-3: close_rejection ────────────────────────────
  300|             "close_rejection":   round(close_rej, 6),
  301|             # ── Fix-2: sweep quality bucket ───────────────────────
  302|             "sweep_quality":     quality,
  303|             # ── Fix-1: deterministic confidence ───────────────────
  304|             "confidence":        round(conf, 4),
  305|             "confidence_band":   band,
  306|             "confidence_components": {
  307|                 # Weighted sub-components
  308|                 "cross_strength":    round(cross_str, 4),
  309|                 "penetration":       round(pen_score, 4),
  310|                 "close_rejection":   round(close_rej, 4),
  311|                 "trace_integrity":   trace_integrity,
  312|                 # Layer-0 product formula
  313|                 "data_completeness": round(d_score, 4),
  314|                 "rule_certainty":    rule_certainty,
  315|                 "fallback_penalty":  round(fb_penalty, 4),
  316|                 "observability":     observability,
  317|                 "schema_validity":   schema_validity,
  318|                 "runtime_integrity": runtime_integrity,
  319|             },
  320|             "confidence_reason": reasons,
  321|             "unknowns":          unknowns,
  322|         }
  323| 
  324|         self._ensure_open()
  325|         line = json.dumps(record, default=str) + "\n"
  326|         self._fh.write(line)
  327|         self._fh.flush()
  328|         self._emit_enveloped(record)

### utils.sweep_trace_logger:_close_rejection  (src/utils/sweep_trace_logger.py:58-80)
   58| def _close_rejection(
   59|     candle_high: float,
   60|     candle_low: float,
   61|     candle_close: float,
   62|     cross_high: bool,
   63|     cross_low: bool,
   64| ) -> float:
   65|     """
   66|     How far close retreated back inside the range after sweeping.
   67| 
   68|     Sweep high → fraction of wick below high: (H−C)/(H−L).
   69|     Sweep low  → fraction of wick above low:  (C−L)/(H−L).
   70| 
   71|     Higher = candle closed back inside = more confidence the sweep was
   72|     a rejection, not a continuation.
   73|     """
   74|     span = max(candle_high - candle_low, _EPS)
   75|     if cross_high:
   76|         return min(max((candle_high - candle_close) / span, 0.0), 1.0)
   77|     if cross_low:
   78|         return min(max((candle_close - candle_low) / span, 0.0), 1.0)
   79|     # expired / no sweep context — neutral
   80|     return 0.5

### utils.sweep_trace_logger:_cross_strength  (src/utils/sweep_trace_logger.py:83-96)
   83| def _cross_strength(
   84|     penetration_points: float,
   85|     candle_high: float,
   86|     candle_low: float,
   87| ) -> float:
   88|     """
   89|     Distance the price penetrated beyond the range boundary, normalised
   90|     by the candle's total range.
   91| 
   92|     Clamped to [0, 1].  A value near 0 means the candle barely exceeded
   93|     the boundary — very little conviction.
   94|     """
   95|     span = max(candle_high - candle_low, _EPS)
   96|     return min(max(penetration_points / span, 0.0), 1.0)

### utils.sweep_trace_logger:_sweep_quality_bucket  (src/utils/sweep_trace_logger.py:104-112)
  104| def _sweep_quality_bucket(penetration_atr: float) -> str:
  105|     """Classify sweep intensity from ATR-normalised penetration."""
  106|     if penetration_atr < 0.10:
  107|         return "WEAK"
  108|     if penetration_atr < 0.30:
  109|         return "NORMAL"
  110|     if penetration_atr < 0.80:
  111|         return "STRONG"
  112|     return "EXTREME"

### utils.sweep_trace_logger:_data_completeness  (src/utils/sweep_trace_logger.py:128-171)
  128| def _data_completeness(
  129|     *,
  130|     range_high: float,
  131|     range_low: float,
  132|     candle_open: float,
  133|     candle_high: float,
  134|     candle_low: float,
  135|     candle_close: float,
  136|     penetration_points: float,
  137|     penetration_atr: float,
  138|     decision: str,
  139|     state_before: str,
  140|     state_after: str,
  141|     expired: bool,
  142|     _required_fields: int = _TRACE_REQUIRED_FIELDS,
  143| ) -> tuple[float, float, list[str]]:
  144|     """
  145|     Count available fields vs required. Returns (score, fallback_penalty, reasons).
  146| 
  147|     field == None or empty string → missing.
  148|     Zero numeric values are considered present (valid).
  149| 
  150|     Each missing field adds +0.05 to fallback_penalty (up to 0.5 cap).
  151|     """
  152|     raw: list[object] = [
  153|         range_high, range_low,
  154|         candle_open, candle_high, candle_low, candle_close,
  155|         penetration_points, penetration_atr,
  156|     ]
  157|     present = sum(1 for v in raw if v is not None)
  158|     present += 1 if decision and decision not in ("NONE", "") else 0
  159|     present += 1 if state_before else 0
  160|     present += 1 if state_after else 0
  161|     present += 1  # expired bool always counts as present
  162|     # cross_high / cross_low always bool — both present
  163|     present += 2
  164| 
  165|     missing = _required_fields - present
  166|     score = present / max(_required_fields, 1)
  167|     fb = min(missing * 0.05, 0.5)
  168|     reasons = []
  169|     if penetration_atr <= 0:
  170|         reasons.append("atr_missing")
  171|     return score, fb, reasons

### utils.sweep_trace_logger:_confidence_band  (src/utils/sweep_trace_logger.py:115-125)
  115| def _confidence_band(conf: float) -> str:
  116|     """Map confidence score to human-readable band for DeepSeek consumption."""
  117|     if conf < 0.30:
  118|         return "VERY_LOW"
  119|     if conf < 0.50:
  120|         return "LOW"
  121|     if conf < 0.70:
  122|         return "MEDIUM"
  123|     if conf < 0.85:
  124|         return "HIGH"
  125|     return "VERY_HIGH"

### utils.sweep_trace_logger:SweepTraceLogger._ensure_open  (src/utils/sweep_trace_logger.py:360-367)
  360|     def _ensure_open(self) -> None:
  361|         if self._fh is not None:
  362|             return
  363|         base = Path("logs") / "execution" / "runs" / self._run_id
  364|         base.mkdir(parents=True, exist_ok=True)
  365|         self._path = base / "sweep_trace.jsonl"
  366|         self._fh = open(self._path, "a", encoding="utf-8")
  367|         _log.info("Sweep trace opened: %s", self._path)
STUBS (callees outside this flow - signature + first docstring line only)
- utils.sweep_trace_logger:SweepTraceLogger._emit_enveloped  src/utils/sweep_trace_logger.py:330  `def _emit_enveloped(self, record: dict) -> None:`  - M1 dual-write: emit the same record as an ENGINE_TELEMETRY envelope
TRIVIAL (omitted, <= 4 lines): _penetration_score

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


============================== PACKET C-0236 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0236 (tier C) - root utils.trade_logger:log_entry
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): log_entry -> _get_logger -> TradeLogger.__init__ -> TradeLogger.log_entry [i] -> _now_iso -> _safe_features -> TradeLogger._write -> TradeLogger._emit_enveloped
- Called from: runtime.backtest_v2:BacktestRunner.__init__, runtime.backtest_v2:BacktestRunner.run, utils.trade_logger:TradeLogger.log_exit, utils.trade_logger:TradeLogger.log_rejection, utils.trade_logger:log_exit

CODE (only these functions are under review; STUBS are context only)
### utils.trade_logger:TradeLogger.__init__  (src/utils/trade_logger.py:99-107)
   99|     def __init__(self, path: Path | str | None = None,
  100|                  instrument: str = "") -> None:
  101|         if path is None:
  102|             if instrument:
  103|                 path = Path(f"logs/fusion_trades_{instrument}.jsonl")
  104|             else:
  105|                 path = DEFAULT_LOG_PATH
  106|         self.path = Path(path)
  107|         self.path.parent.mkdir(parents=True, exist_ok=True)

### utils.trade_logger:TradeLogger.log_entry  (src/utils/trade_logger.py:111-163)
  111|     def log_entry(
  112|         self,
  113|         trade_id:      str,
  114|         instrument:    str,
  115|         direction:     str,
  116|         session:       str,
  117|         regime:        str,
  118|         features:      dict,
  119|         fusion_result: "Union[FusionResult, dict]",
  120|         risk_pct:      float,
  121|         entry_price:   float,
  122|         sl_price:      float,
  123|         tp1_price:     float,
  124|         tp2_price:     float,
  125|         opened_at:     Optional[datetime] = None,
  126|         provenance:         Optional[dict] = None,
  127|         feature_vector_sha: str = "",
  128|         gates_fired:        Optional[dict] = None,
  129|     ) -> None:
  130|         """
  131|         Called immediately after a trade is opened.
  132|         Write everything needed to later reconstruct the decision.
  133| 
  134|         provenance / feature_vector_sha / gates_fired (target-strategy-architecture.md
  135|         §13 item8 / §9 — additive, default-empty so existing readers are unaffected):
  136|           provenance         — TradeProvenanceV1.to_dict() (config version/hash, model
  137|                                 pins, strategy_id) — WHY this trade was allowed to exist.
  138|           feature_vector_sha — sha256 fingerprint of the canonical feature vector at
  139|                                 decision time, so the exact market state is joinable
  140|                                 without storing the full vector on every line.
  141|           gates_fired        — the CRTConfig threshold snapshot active for this trade
  142|                                 (dataclasses.asdict(crt_cfg)) — WHAT let it through.
  143|         """
  144|         record = {
  145|             "event":       "ENTRY",
  146|             "trade_id":    trade_id,
  147|             "timestamp":   _now_iso(opened_at),
  148|             "instrument":  instrument,
  149|             "direction":   str(direction),
  150|             "session":     session,
  151|             "regime":      regime,
  152|             "features":    _safe_features(features),
  153|             "fusion":      fusion_result.to_dict() if hasattr(fusion_result, "to_dict") else (fusion_result or {}),
  154|             "risk_pct":    round(risk_pct, 6),
  155|             "entry_price": round(entry_price, 6),
  156|             "sl_price":    round(sl_price,    6),
  157|             "tp1_price":   round(tp1_price,   6),
  158|             "tp2_price":   round(tp2_price,   6),
  159|             "provenance":         provenance or {},
  160|             "feature_vector_sha": feature_vector_sha,
  161|             "gates_fired":        gates_fired or {},
  162|         }
  163|         self._write(record)

### utils.trade_logger:_safe_features  (src/utils/trade_logger.py:256-268)
  256| def _safe_features(features: dict) -> dict:
  257|     """Round floats for compact storage; skip None values."""
  258|     if not features:
  259|         return {}
  260|     out = {}
  261|     for k, v in features.items():
  262|         if v is None:
  263|             continue
  264|         try:
  265|             out[k] = round(float(v), 6)
  266|         except (TypeError, ValueError):
  267|             out[k] = v
  268|     return out

### utils.trade_logger:TradeLogger._write  (src/utils/trade_logger.py:217-223)
  217|     def _write(self, record: dict) -> None:
  218|         try:
  219|             with open(self.path, "a", encoding="utf-8") as fh:
  220|                 fh.write(json.dumps(record) + "\n")
  221|         except Exception as e:
  222|             log.error(f"TradeLogger write failed: {e}")
  223|         self._emit_enveloped(record)

### utils.trade_logger:TradeLogger._emit_enveloped  (src/utils/trade_logger.py:225-243)
  225|     def _emit_enveloped(self, record: dict) -> None:
  226|         """M1 dual-write: emit the same record as a canonical TRADE_LIFECYCLE envelope
  227|         to logs/trade_lifecycle.jsonl. Read-only projection of the flat record — the
  228|         flat write above is the source of truth and is never altered. Fail-open: any
  229|         error is swallowed so trade logging and replay are never disrupted."""
  230|         if not _ENVELOPE_OK:
  231|             return
  232|         try:
  233|             env = make_event_envelope(
  234|                 event_type = EventType.TRADE_LIFECYCLE.value,  # plain string, matches existing emitters
  235|                 instrument = str(record.get("instrument", "")),
  236|                 source     = "TradeLogger",
  237|                 payload    = record,
  238|             )
  239|             TRADE_LIFECYCLE_LOG.parent.mkdir(parents=True, exist_ok=True)
  240|             with open(TRADE_LIFECYCLE_LOG, "a", encoding="utf-8") as fh:
  241|                 fh.write(json.dumps(env) + "\n")
  242|         except Exception as e:  # noqa: BLE001
  243|             log.debug(f"TradeLogger envelope emit failed: {e}")
STUBS (callees outside this flow - signature + first docstring line only)
- events.event_fabric:make_event_envelope  src/events/event_fabric.py:119  `def make_event_envelope(`  - Create a canonical event envelope.
TRIVIAL (omitted, <= 4 lines): log_entry, _get_logger, _now_iso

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

