
============================== PACKET B-0459 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0459 (tier B) - root validation_access.ladder:run_ladder
- Intended behaviour (spec):
  [validation_access.ladder] (authority: src/validation_access/ladder.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - VA-XAUUSD-M15 sequential validation ladder: S → I → F → E.
  - Design freeze: docs/governance/VALIDATION_ACCESS_VA_XAUUSD_M15.md
  - Authority: access/packaging only — no runtime, fusion, sizing, or promotion.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): run_ladder -> _utc_now -> _run_id -> _active_version -> _blocked -> _overall_status
- Called from: scripts.governance.validation_access_cli:main

CODE (only these functions are under review; STUBS are context only)
### validation_access.ladder:run_ladder  (src/validation_access/ladder.py:488-555)
  488| def run_ladder(
  489|     root: Path | None = None,
  490|     *,
  491|     live_story: bool = False,
  492|     live_impl: bool = False,
  493|     run_id: str | None = None,
  494|     s_fn: Optional[Callable[..., RungResult]] = None,
  495|     i_fn: Optional[Callable[..., RungResult]] = None,
  496|     f_fn: Optional[Callable[..., RungResult]] = None,
  497|     e_fn: Optional[Callable[..., RungResult]] = None,
  498| ) -> LadderResult:
  499|     """Run S→I→F→E with gating. Optional *_fn hooks for tests."""
  500|     root = Path(root) if root is not None else _ROOT
  501|     started = _utc_now()
  502|     rid = run_id or _run_id()
  503|     av = _active_version(root)
  504|     rungs: dict[str, RungResult] = {}
  505| 
  506|     s_runner = s_fn if s_fn is not None else _run_s
  507|     i_runner = i_fn if i_fn is not None else _run_i
  508|     f_runner = f_fn if f_fn is not None else _run_f
  509|     e_runner = e_fn if e_fn is not None else _run_e
  510| 
  511|     rungs["S"] = s_runner(root, live_story=live_story)
  512| 
  513|     if rungs["S"].status != "PASS":
  514|         rungs["I"] = _blocked("I", "implementation_model_harness", "S", "blocked: S not PASS")
  515|         rungs["F"] = _blocked("F", "feature_cert_ontology_surface", "S", "blocked: S not PASS")
  516|         rungs["E"] = _blocked("E", "economic_measurement_contract", "S", "blocked: S not PASS")
  517|     else:
  518|         rungs["I"] = i_runner(root, live_impl=live_impl)
  519|         if rungs["I"].status != "PASS":
  520|             rungs["F"] = _blocked(
  521|                 "F", "feature_cert_ontology_surface", "I", "blocked: I not PASS"
  522|             )
  523|             rungs["E"] = _blocked(
  524|                 "E", "economic_measurement_contract", "I", "blocked: I not PASS"
  525|             )
  526|         else:
  527|             rungs["F"] = f_runner(root)
  528|             # E always after F (status-only even if F PARTIAL/FAIL)
  529|             rungs["E"] = e_runner(root)
  530| 
  531|     finished = _utc_now()
  532|     overall = _overall_status(rungs)
  533| 
  534|     return LadderResult(
  535|         design_id=DESIGN_ID,
  536|         instrument=INSTRUMENT,
  537|         timeframe=TIMEFRAME,
  538|         run_id=rid,
  539|         started_utc=started,
  540|         finished_utc=finished,
  541|         active_version=av,
  542|         rungs=rungs,
  543|         overall_status=overall,
  544|         authority_note=(
  545|             "Access/packaging only. No runtime, fusion, sizing, or promotion authority. "
  546|             "Semantic story layer remains descriptive (§6.5)."
  547|         ),
  548|         options={
  549|             "live_story": live_story,
  550|             "live_impl": live_impl,
  551|             "ohlc": OHLC_REL,
  552|             "ohlc_present": (root / OHLC_REL).is_file(),
  553|             "ohlc_sha256": _sha256_file(root / OHLC_REL),
  554|         },
  555|     )

### validation_access.ladder:_active_version  (src/validation_access/ladder.py:86-93)
   86| def _active_version(root: Path) -> Optional[str]:
   87|     p = root / "configs" / "production" / "ACTIVE_VERSION"
   88|     if not p.is_file():
   89|         return None
   90|     try:
   91|         return p.read_text(encoding="utf-8").strip() or None
   92|     except OSError:
   93|         return None

### validation_access.ladder:_blocked  (src/validation_access/ladder.py:96-103)
   96| def _blocked(code: str, name: str, by: str, reason: str) -> RungResult:
   97|     return RungResult(
   98|         code=code,
   99|         name=name,
  100|         status=f"BLOCKED_BY_{by}",
  101|         summary=reason,
  102|         blockers=[by],
  103|     )

### validation_access.ladder:_overall_status  (src/validation_access/ladder.py:462-485)
  462| def _overall_status(rungs: dict[str, RungResult]) -> str:
  463|     """Overall access status. E=OPEN and F=PARTIAL are terminal-but-honest, not hard fail."""
  464|     for code in RUNG_ORDER:
  465|         st = rungs[code].status
  466|         if st.startswith("BLOCKED"):
  467|             return st
  468|         if st in ("FAIL", "ERROR"):
  469|             # F FAIL still allowed E to run; report F_FAIL if E already present
  470|             if code == "F" and "E" in rungs:
  471|                 if rungs["E"].status == "OPEN":
  472|                     return "LADDER_COMPLETE_F_FAIL_E_OPEN"
  473|                 return f"F_{st}"
  474|             return f"{code}_{st}"
  475|     f_st = rungs["F"].status
  476|     e_st = rungs["E"].status
  477|     if e_st == "OPEN" and f_st == "PARTIAL":
  478|         return "LADDER_COMPLETE_F_PARTIAL_E_OPEN"
  479|     if e_st == "OPEN":
  480|         return "LADDER_COMPLETE_E_OPEN"
  481|     if f_st == "PARTIAL":
  482|         return "LADDER_COMPLETE_F_PARTIAL"
  483|     if e_st == "PASS" and f_st == "PASS":
  484|         return "LADDER_COMPLETE_ALL_PASS"
  485|     return "LADDER_COMPLETE"
STUBS (callees outside this flow - signature + first docstring line only)
- validation_access.ladder:_sha256_file  src/validation_access/ladder.py:76  `def _sha256_file(path: Path) -> Optional[str]:`
TRIVIAL (omitted, <= 4 lines): _utc_now, _run_id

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


============================== PACKET B-0460 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0460 (tier B) - root validation_access.surfaces:write_evidence_pack
- Intended behaviour (spec):
  [validation_access.surfaces] (authority: src/validation_access/surfaces.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Dual surfaces for VA-XAUUSD-M15: Surface A (CLI) and Surface B (evidence pack).
  - Separated by design — never merge pack JSON into CLI narrative or vice versa.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): write_evidence_pack -> _rung_dict -> write_cli_summary_md -> format_cli_report
- Called from: scripts.governance.validation_access_cli:main

CODE (only these functions are under review; STUBS are context only)
### validation_access.surfaces:write_evidence_pack  (src/validation_access/surfaces.py:100-212)
  100| def write_evidence_pack(result: LadderResult, root: Path) -> Path:
  101|     """Write separated evidence pack. Returns pack directory."""
  102|     pack_dir = root / PACK_REL_ROOT / result.run_id
  103|     pack_dir.mkdir(parents=True, exist_ok=True)
  104| 
  105|     manifest = {
  106|         "design_id": result.design_id,
  107|         "run_id": result.run_id,
  108|         "instrument": result.instrument,
  109|         "timeframe": result.timeframe,
  110|         "started_utc": result.started_utc,
  111|         "finished_utc": result.finished_utc,
  112|         "active_version": result.active_version,
  113|         "overall_status": result.overall_status,
  114|         "authority_note": result.authority_note,
  115|         "options": result.options,
  116|         "llm_instruction": (
  117|             "Descriptive evidence pack only. Do not promote, size, or claim edge. "
  118|             "Authority ladder §6.5. E=OPEN means no sealed measurement contract."
  119|         ),
  120|         "surfaces": {
  121|             "A": "CLI ladder (ladder_cli.md / stdout) — human",
  122|             "B": "this pack — LLM/archive",
  123|         },
  124|     }
  125|     (pack_dir / "manifest.json").write_text(
  126|         json.dumps(manifest, indent=2), encoding="utf-8"
  127|     )
  128| 
  129|     ladder = {
  130|         "run_id": result.run_id,
  131|         "overall_status": result.overall_status,
  132|         "rung_order": list(RUNG_ORDER),
  133|         "rungs": {code: _rung_dict(result.rungs[code]) for code in RUNG_ORDER},
  134|     }
  135|     (pack_dir / "ladder.json").write_text(
  136|         json.dumps(ladder, indent=2), encoding="utf-8"
  137|     )
  138| 
  139|     # Per-rung slim files
  140|     s_dir = pack_dir / "S_story"
  141|     s_dir.mkdir(exist_ok=True)
  142|     (s_dir / "golden_summary.json").write_text(
  143|         json.dumps(_rung_dict(result.rungs["S"]), indent=2), encoding="utf-8"
  144|     )
  145| 
  146|     i_dir = pack_dir / "I_impl"
  147|     i_dir.mkdir(exist_ok=True)
  148|     (i_dir / "harness_summary.json").write_text(
  149|         json.dumps(_rung_dict(result.rungs["I"]), indent=2), encoding="utf-8"
  150|     )
  151| 
  152|     f_dir = pack_dir / "F_feature"
  153|     f_dir.mkdir(exist_ok=True)
  154|     (f_dir / "surface_summary.json").write_text(
  155|         json.dumps(_rung_dict(result.rungs["F"]), indent=2), encoding="utf-8"
  156|     )
  157| 
  158|     e_dir = pack_dir / "E_economic"
  159|     e_dir.mkdir(exist_ok=True)
  160|     (e_dir / "measurement_status.json").write_text(
  161|         json.dumps(_rung_dict(result.rungs["E"]), indent=2), encoding="utf-8"
  162|     )
  163| 
  164|     index_md = [
  165|         f"# Evidence Pack INDEX — {result.design_id}",
  166|         "",
  167|         f"**run_id:** `{result.run_id}`  ",
  168|         f"**overall:** `{result.overall_status}`  ",
  169|         f"**ACTIVE_VERSION:** `{result.active_version}`",
  170|         "",
  171|         "## Files",
  172|         "",
  173|         "| File | Content |",
  174|         "|---|---|",
  175|         "| `manifest.json` | run identity + authority note |",
  176|         "| `ladder.json` | full S→I→F→E machine status |",
  177|         "| `S_story/golden_summary.json` | story six-layer |",
  178|         "| `I_impl/harness_summary.json` | implementation harness |",
  179|         "| `F_feature/surface_summary.json` | feature surface cert |",
  180|         "| `E_economic/measurement_status.json` | measurement contract status |",
  181|         "",
  182|         "## Rung snapshot",
  183|         "",
  184|         "| Rung | Status | Summary |",
  185|         "|---|---|---|",
  186|     ]
  187|     for code in RUNG_ORDER:
  188|         r = result.rungs[code]
  189|         index_md.append(f"| {code} | {r.status} | {r.summary} |")
  190|     index_md += [
  191|         "",
  192|         "> Surface B only. Do not treat this as the human CLI surface.",
  193|         f"> {result.authority_note}",
  194|         "",
  195|     ]
  196|     (pack_dir / "INDEX.md").write_text("\n".join(index_md), encoding="utf-8")
  197| 
  198|     # Also write Surface A summary beside pack (linked, not merged)
  199|     write_cli_summary_md(result, pack_dir / "ladder_cli.md")
  200| 
  201|     # Stable LATEST pointer (copy of ladder.json path only)
  202|     latest = root / PACK_REL_ROOT / "LATEST"
  203|     latest.mkdir(parents=True, exist_ok=True)
  204|     (latest / "run_id.txt").write_text(result.run_id + "\n", encoding="utf-8")
  205|     (latest / "ladder.json").write_text(
  206|         json.dumps(ladder, indent=2), encoding="utf-8"
  207|     )
  208|     (latest / "manifest.json").write_text(
  209|         json.dumps(manifest, indent=2), encoding="utf-8"
  210|     )
  211| 
  212|     return pack_dir

### validation_access.surfaces:_rung_dict  (src/validation_access/surfaces.py:16-25)
   16| def _rung_dict(r: RungResult) -> dict[str, Any]:
   17|     return {
   18|         "code": r.code,
   19|         "name": r.name,
   20|         "status": r.status,
   21|         "summary": r.summary,
   22|         "details": r.details,
   23|         "blockers": r.blockers,
   24|         "evidence_paths": r.evidence_paths,
   25|     }

### validation_access.surfaces:write_cli_summary_md  (src/validation_access/surfaces.py:71-95)
   71| def write_cli_summary_md(result: LadderResult, path: Path) -> Path:
   72|     path.parent.mkdir(parents=True, exist_ok=True)
   73|     body = [
   74|         f"# Validation Access CLI — {result.design_id}",
   75|         "",
   76|         f"- run_id: `{result.run_id}`",
   77|         f"- instrument: `{result.instrument}` `{result.timeframe}`",
   78|         f"- overall: **{result.overall_status}**",
   79|         f"- ACTIVE_VERSION: `{result.active_version}`",
   80|         "",
   81|         "| Rung | Status | Summary |",
   82|         "|---|---|---|",
   83|     ]
   84|     for code in RUNG_ORDER:
   85|         r = result.rungs[code]
   86|         body.append(f"| {code} | {r.status} | {r.summary} |")
   87|     body += [
   88|         "",
   89|         "> Surface A only. Evidence pack is Surface B (separate files).",
   90|         "",
   91|         format_cli_report(result),
   92|         "",
   93|     ]
   94|     path.write_text("\n".join(body), encoding="utf-8")
   95|     return path

### validation_access.surfaces:format_cli_report  (src/validation_access/surfaces.py:30-68)
   30| def format_cli_report(result: LadderResult) -> str:
   31|     lines = [
   32|         f"=== VALIDATION ACCESS {result.design_id} ===",
   33|         f"instrument={result.instrument}  tf={result.timeframe}  run_id={result.run_id}",
   34|         f"ACTIVE_VERSION={result.active_version}",
   35|         f"started={result.started_utc}  finished={result.finished_utc}",
   36|         f"overall={result.overall_status}",
   37|         f"authority: {result.authority_note}",
   38|         "",
   39|         f"{'Rung':<4} {'Status':<22} {'Name':<32} Summary",
   40|         "-" * 100,
   41|     ]
   42|     for code in RUNG_ORDER:
   43|         r = result.rungs[code]
   44|         lines.append(
   45|             f"{code:<4} {r.status:<22} {r.name:<32} {r.summary}"
   46|         )
   47|     lines += [
   48|         "",
   49|         "Sequence: S → I → F → E (gating).",
   50|         "Surface A = this CLI report only.",
   51|         "Surface B = evidence pack under results/validation_access/xauusd_m15/<run_id>/",
   52|         "",
   53|     ]
   54|     # Compact I modes if present
   55|     i = result.rungs.get("I")
   56|     if i and isinstance(i.details.get("failure_mode_summary"), dict):
   57|         lines.append("I failure modes:")
   58|         for k, v in i.details["failure_mode_summary"].items():
   59|             lines.append(f"  - {k}: {v}")
   60|         lines.append("")
   61|     e = result.rungs.get("E")
   62|     if e and e.status == "OPEN":
   63|         lines.append(
   64|             "E=OPEN is expected until a sealed MC-* exists. "
   65|             "Does not invalidate S/I/F access."
   66|         )
   67|         lines.append("")
   68|     return "\n".join(lines)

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


============================== PACKET B-0029 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0029 (tier B) - root events.event_fabric:_GenerationCounter.__init__
- Intended behaviour (spec):
  [events.event_fabric] (authority: src/events/event_fabric.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - event_fabric.py =============== Canonical Event Fabric for the Tradelatest runtime.
  - Every cross-component event (decision, cognitive telemetry, engine telemetry, decision lineage, drift audit) is wrapped in a canonical envelope that provides: - event_id : 8-char hex UUID fragment — unique per event - generation : monotonic per-process counter — total ordering within session - event_type : one of EventType constants — filter/route by type - instrument : symbol (e.g. "ETHUSDT") — filter by instrument - source : originating component name — causal attribution - timestamp : ISO-8601 UTC string - schema_hash : FEATURE_ORDER_HASH at emission time — detect schema drift - parent_even
  - Generation counter is per-process, monotonic, thread-safe. It is NOT cross-process — do not use it to correlate events across restarts. Use event_id for correlation; use generation for ordering within one session.
  - Schema hash: FEATURE_ORDER_HASH from feature_schema.py. If a downstream record's schema_hash differs from the current FEATURE_ORDER_HASH, that record was produced under a different schema — truncation or retraining needed.
  - Usage: from events.event_fabric import make_event_envelope, EventType record = make_event_envelope( event_type = EventType.DECISION_SNAPSHOT, instrument = "ETHUSDT", source = "EngineRunner", payload = {"decision": "ACCEPT", "score": 0.72}, parent_event_id = "", ) # record["event_id"], record["generation"], record["schema_hash"] all populated
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _GenerationCounter.__init__ -> _GenerationCounter.current [i] -> current_generation [i] -> _resolve_schema_hash [i] -> make_decision_snapshot_envelope [i] -> make_event_envelope -> _GenerationCounter.next [i]
- Called from: cognitive.cognitive_bus:CognitiveBus._emit_replay_query, cognitive.cognitive_bus:CognitiveBus._process, config_layer.crt_engine_v2:EventLogger._emit_enveloped, core.engine_runner:EngineRunner.run, core.engine_runner:_emit_enveloped_jsonl

CODE (only these functions are under review; STUBS are context only)
### events.event_fabric:_resolve_schema_hash  (src/events/event_fabric.py:104-110)
  104| def _resolve_schema_hash() -> str:
  105|     """Return FEATURE_ORDER_HASH from feature_schema. Fail-open: '' on ImportError."""
  106|     try:
  107|         from features.feature_schema import FEATURE_ORDER_HASH  # noqa: PLC0415
  108|         return FEATURE_ORDER_HASH
  109|     except Exception:
  110|         return ""

### events.event_fabric:make_decision_snapshot_envelope  (src/events/event_fabric.py:160-189)
  160| def make_decision_snapshot_envelope(
  161|     instrument:    str,
  162|     source:        str,
  163|     decision_id:   str,
  164|     decision:      str,
  165|     score:         float,
  166|     cluster_id:    int,
  167|     features_hash: str = "",
  168| ) -> dict:
  169|     """
  170|     Convenience wrapper for DECISION_SNAPSHOT events.
  171| 
  172|     Parameters
  173|     ----------
  174|     features_hash : optional SHA-256[:8] of the canonical feature vector values
  175|                     (distinct from schema_hash which hashes feature *names*).
  176|                     Used to detect identical market states across sessions.
  177|     """
  178|     return make_event_envelope(
  179|         event_type = EventType.DECISION_SNAPSHOT,
  180|         instrument = instrument,
  181|         source     = source,
  182|         payload    = {
  183|             "decision_id":   decision_id,
  184|             "decision":      decision,
  185|             "score":         round(float(score), 4),
  186|             "cluster_id":    int(cluster_id),
  187|             "features_hash": features_hash,
  188|         },
  189|     )

### events.event_fabric:make_event_envelope  (src/events/event_fabric.py:119-157)
  119| def make_event_envelope(
  120|     event_type:       str,
  121|     instrument:       str,
  122|     source:           str,
  123|     payload:          dict,
  124|     schema_hash:      str = "",
  125|     parent_event_id:  str = "",
  126| ) -> dict:
  127|     """
  128|     Create a canonical event envelope.
  129| 
  130|     Parameters
  131|     ----------
  132|     event_type       : EventType constant (or raw string for forward compat)
  133|     instrument       : instrument symbol (e.g. "ETHUSDT"; "" for system-level events)
  134|     source           : originating component name (e.g. "EngineRunner", "CognitiveBus")
  135|     payload          : event-specific data dict (caller-owned; not deep-copied)
  136|     schema_hash      : FEATURE_ORDER_HASH — auto-filled from cached module value if ""
  137|     parent_event_id  : event_id of the triggering parent event ("" = root event)
  138| 
  139|     Returns
  140|     -------
  141|     dict — canonical event record; json.dumps()-safe when payload is json-safe.
  142| 
  143|     Performance note:
  144|     make_event_envelope() is O(1) — uuid hex + lock acquire/release + strftime.
  145|     Execution plane impact: < 1 μs on modern hardware. Safe to call per-bar.
  146|     """
  147|     return {
  148|         "event_id":        _uuid.uuid4().hex[:8],
  149|         "generation":      _GENERATION.next(),
  150|         "event_type":      str(event_type),
  151|         "instrument":      instrument,
  152|         "source":          source,
  153|         "timestamp":       time.strftime("%Y-%m-%dT%H:%M:%SZ"),
  154|         "schema_hash":     schema_hash if schema_hash else _SCHEMA_HASH,
  155|         "parent_event_id": parent_event_id,
  156|         "payload":         payload,
  157|     }
TRIVIAL (omitted, <= 4 lines): _GenerationCounter.__init__, _GenerationCounter.current, current_generation, _GenerationCounter.next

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

