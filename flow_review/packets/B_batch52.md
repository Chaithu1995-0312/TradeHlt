
============================== PACKET B-0044 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0044 (tier B) - root governance.hypothesis_registry:HypothesisRegistry.validate_all
- Intended behaviour (spec):
  [governance.hypothesis_registry] (authority: src/governance/hypothesis_registry.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - HypothesisRegistry — queryable, append-only registry of research hypotheses (H-ids).
  - One JSONL line per hypothesis at ``data/hypothesis_registry.jsonl``, linking each falsifiable statement to its findings (``docs/current-findings.md``), the ``active_models.yaml`` models it speaks about, its in-code twins (research ``HYPOTHESIS_REGISTRY``), and pre-registration docs. Sibling of ``governance.framework_registry`` — same persistence (``utils.jsonl_writer``), same seed-script committed-truth pattern (``scripts/governance/seed_hypothesis_registry.py``), same append-only discipline (§6.2 rule 4: a status flip is a NEW line; ``load()`` keeps latest per id).
  - Authority (CLAUDE.md §6.5 Authority Ladder — non-negotiable): every record's ``authority`` is the pinned literal ``"research"``. ``status: validated`` is a *research* verdict only; this registry defines NO promotion thresholds — the only promotion path remains the M4 ``QualificationGate`` (``src/research/qualification.py``) → ``ConfigValidator`` → ``PromotionManager``. ``validate_record`` rejects unknown keys so authority-granting fields (``promotion_requirements``, ``min_delta_g001``, …) can never enter the schema.
  - Schema doc: ``docs/reference/schemas.md §9.6``. Enforced by ``tests/test_hypothesis_registry.py``. CI gate: ``python scripts/governance/query_hypotheses.py --validate``.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): HypothesisRegistry.validate_all -> HypothesisRegistry.validate_findings -> HypothesisRegistry.validate_paths -> HypothesisRegistry.append [i] -> HypothesisRegistry.validate_record -> HypothesisRegistry.dump [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### governance.hypothesis_registry:HypothesisRegistry.validate_findings  (src/governance/hypothesis_registry.py:103-111)
  103|     def validate_findings(self, findings_doc: "Path | str" = _FINDINGS_DOC) -> list[ValidationError]:
  104|         """Every findings[] id exists in docs/current-findings.md (reuses the framework parser)."""
  105|         known = valid_finding_ids(findings_doc)
  106|         errors: list[ValidationError] = []
  107|         for r in self.records:
  108|             for fid in r.get("findings") or []:
  109|                 if fid not in known:
  110|                     errors.append(ValidationError(r["id"], "finding", f"unknown finding {fid}"))
  111|         return errors

### governance.hypothesis_registry:HypothesisRegistry.validate_paths  (src/governance/hypothesis_registry.py:122-132)
  122|     def validate_paths(self) -> list[ValidationError]:
  123|         """Every programs[] path and evidence[].path resolves on disk (existence only)."""
  124|         errors: list[ValidationError] = []
  125|         for r in self.records:
  126|             for p in r.get("programs") or []:
  127|                 if not Path(p).exists():
  128|                     errors.append(ValidationError(r["id"], "program", f"path not found: {p}"))
  129|             for ev in r.get("evidence") or []:
  130|                 if not Path(ev.get("path", "")).exists():
  131|                     errors.append(ValidationError(r["id"], "evidence", f"path not found: {ev.get('path')}"))
  132|         return errors

### governance.hypothesis_registry:HypothesisRegistry.append  (src/governance/hypothesis_registry.py:139-145)
  139|     def append(self, record: dict) -> None:
  140|         """Append one validated line (append-only), updating the in-memory view."""
  141|         self.validate_record(record)
  142|         if self.path is None:
  143|             raise ValueError("HypothesisRegistry.append: no path set (call load() or pass path=)")
  144|         append_jsonl(self.path, record)
  145|         self._records[record["id"]] = record

### governance.hypothesis_registry:HypothesisRegistry.validate_record  (src/governance/hypothesis_registry.py:150-178)
  150|     def validate_record(record: dict) -> None:
  151|         """Raise ValueError on schema / enum / authority violation. Unknown keys are REJECTED —
  152|         the §6.5 defense: authority-granting fields can never be smuggled into the schema."""
  153|         missing = [f for f in _REQUIRED_FIELDS if f not in record]
  154|         if missing:
  155|             raise ValueError(f"record {record.get('id')!r} missing fields: {missing}")
  156|         unknown = [k for k in record if k not in _REQUIRED_FIELDS]
  157|         if unknown:
  158|             raise ValueError(
  159|                 f"{record.get('id')!r}: unknown keys {unknown} — the hypothesis schema is closed "
  160|                 "(§6.5: no promotion/threshold fields may enter a registry)"
  161|             )
  162|         hid = record["id"]
  163|         if not isinstance(hid, str) or not _ID_RE.match(hid):
  164|             raise ValueError(f"id must match H-NNN, got {hid!r}")
  165|         if not record["statement"] or not isinstance(record["statement"], str):
  166|             raise ValueError(f"{hid}: statement must be a non-empty string")
  167|         if record["status"] not in STATUS_ENUM:
  168|             raise ValueError(f"{hid}: status {record['status']!r} not in {sorted(STATUS_ENUM)}")
  169|         if record["authority"] != AUTHORITY:
  170|             raise ValueError(f"{hid}: authority must be the pinned literal {AUTHORITY!r} (§6.5)")
  171|         for list_field in _LIST_FIELDS:
  172|             if not isinstance(record[list_field], list):
  173|                 raise ValueError(f"{hid}: {list_field} must be a list")
  174|         for ev in record["evidence"]:
  175|             if not isinstance(ev, dict) or "path" not in ev:
  176|                 raise ValueError(f"{hid}: evidence entry missing 'path': {ev!r}")
  177|             if ev.get("type") not in _EVIDENCE_TYPE_ENUM:
  178|                 raise ValueError(f"{hid}: evidence type {ev.get('type')!r} not in {sorted(_EVIDENCE_TYPE_ENUM)}")

### governance.hypothesis_registry:HypothesisRegistry.dump  (src/governance/hypothesis_registry.py:181-200)
  181|     def dump(path: "Path | str", records: list[dict]) -> int:
  182|         """Validate + write all records deterministically (overwrite, sorted by id).
  183| 
  184|         Used by the seed script. Byte-stable across reruns (no timestamps generated here).
  185|         """
  186|         import json
  187| 
  188|         seen: set[str] = set()
  189|         for rec in records:
  190|             HypothesisRegistry.validate_record(rec)
  191|             if rec["id"] in seen:
  192|                 raise ValueError(f"duplicate id in seed set: {rec['id']}")
  193|             seen.add(rec["id"])
  194|         p = Path(path)
  195|         p.parent.mkdir(parents=True, exist_ok=True)
  196|         ordered = sorted(records, key=lambda r: r["id"])
  197|         with p.open("w", encoding="utf-8") as fh:
  198|             for rec in ordered:
  199|                 fh.write(json.dumps(rec, ensure_ascii=False, sort_keys=True) + "\n")
  200|         return len(ordered)
STUBS (callees outside this flow - signature + first docstring line only)
- governance.framework_registry:valid_finding_ids  src/governance/framework_registry.py:80  `def valid_finding_ids(findings_doc: "Path | str" = _FINDINGS_DOC) -> set[str]:`  - All F-NNN ids declared in the living findings doc (terminal included; existence only).
- utils.jsonl_writer:append_jsonl  src/utils/jsonl_writer.py:23  `def append_jsonl(path: "Path | str", record: dict, *, fail_silent: bool = False) -> None:`  - Append one JSON record as a line to *path* (creating parent dirs).
TRIVIAL (omitted, <= 4 lines): HypothesisRegistry.validate_all

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
governance.framework_registry.ValidationError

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


============================== PACKET B-0045 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0045 (tier B) - root governance.identity_chain:check_run
- Intended behaviour (spec):
  [governance.identity_chain] (authority: src/governance/identity_chain.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - identity_chain.py — the Phase 3 closed identity chain, 7-invariant fail-loud checker.
  - The single entry point that MECHANICALLY verifies the identity chain across the Spine journal (trades.csv), Oracle labeler (labels.csv), layer-trace (L8), journal, and engine telemetry (crt_telemetry.jsonl), all joined through the canonical bar-clock bridge.
  - INVARIANTS ---------- I1 telemetry_envelope_uniformity every crt_telemetry record carries non-empty run_id / instrument / timeframe / corpus_sha256. I2 accepted_lifecycle_completeness every CANDIDATE_LIFECYCLE row has candidate_id; every ACCEPTED row additionally has trade_id + bar_ts. I3 bridge_monotonicity DECISION_DISTANCE bar_ts is non-decreasing with candle_index; bar-identity rows are non-decreasing with bar_index (the clock never runs backwards). I4 trade_lifecycle_bidirectional every trades.csv candidate_id maps to EXACTLY ONE lifecycle row (missing or duplicated = FAIL). I5 strict_acc
  - SKIP semantics: an invariant whose input file was not supplied is recorded SKIP (graceful partial activation); FAIL is reserved for a real invariant violation and forces a non-zero CLI exit. Nothing here computes a market quantity — it only verifies identity joins.
  - Two verdict modes (``check_run(..., require_all=...)``): - default (``require_all=False``): a run is CLOSED iff no invariant FAILs. SKIP passes. This is the graceful-partial-activation mode for step-by-step wiring (e.g. telemetry-only) and is unchanged behavior. - strict (``require_all=True``): a run is CLOSED iff every invariant is PASS. A SKIP is treated as a violation. Use this once all five input streams are expected to be present — it is the only mode that actually proves the chain is closed end to end; the default mode proves only that nothing *checked* failed, which is a materially weak
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): verify_bridge_monotonicity -> _decision_records -> _norm_ts -> verify_trade_lifecycle_bidirectional [i] -> verify_strict_accepted_resolution [i] -> _post_commit_vetoed -> verify_l8_set_closure [i] -> verify_label_provenance [i]
- Called from: governance.identity_chain:check_run

CODE (only these functions are under review; STUBS are context only)
### governance.identity_chain:verify_bridge_monotonicity  (src/governance/identity_chain.py:187-225)
  187| def verify_bridge_monotonicity(
  188|     telemetry: list[dict],
  189|     bar_identity: Optional[list[dict]],
  190| ) -> tuple[str, str]:
  191|     """The bar clock never runs backwards: emitted rows must be non-decreasing in bar_ts.
  192| 
  193|     Index-coupled checks would miss exactly the drift class Phase 3 exists for (two streams
  194|     counting the same clock differently), so this is timestamp-only: a row that is emitted
  195|     later in the stream but carries an EARLIER canonical bar time is a clock violation.
  196|     """
  197|     problems = []
  198|     prev_ts = None
  199|     for i, r in enumerate(_decision_records(telemetry)):
  200|         ts = _norm_ts(r.get("bar_ts"))
  201|         if ts is None:
  202|             problems.append(
  203|                 f"DECISION_DISTANCE[{i}] missing bar_ts (candle_index={r.get('candle_index')})"
  204|             )
  205|             continue
  206|         if prev_ts is not None and ts < prev_ts:
  207|             problems.append(f"DECISION_DISTANCE[{i}] bar_ts went backwards: {prev_ts} -> {ts}")
  208|         prev_ts = ts
  209|     if bar_identity:
  210|         last_ts = None
  211|         for i, b in enumerate(bar_identity):
  212|             ts = _norm_ts(b.get("bar_open_ts"))
  213|             if ts is None:
  214|                 problems.append(f"bar_identity[{i}] missing bar_open_ts")
  215|                 continue
  216|             if last_ts is not None and ts < last_ts:
  217|                 problems.append(
  218|                     f"bar_identity[{i}] bar_open_ts went backwards: {last_ts} -> {ts} "
  219|                     f"(bar_index={b.get('bar_index')})"
  220|                 )
  221|             last_ts = ts
  222|     if problems:
  223|         return FAIL, "; ".join(problems[:8])
  224|     n = len(_decision_records(telemetry)) + (len(bar_identity) if bar_identity else 0)
  225|     return PASS, f"bar clock monotone across {n} index->ts observations"

### governance.identity_chain:_norm_ts  (src/governance/identity_chain.py:129-136)
  129| def _norm_ts(value) -> Optional[str]:
  130|     """Best-effort canonical bar ts; None when absent/empty; raises on unparseable."""
  131|     if value is None:
  132|         return None
  133|     s = str(value).strip()
  134|     if s == "" or s == "None":
  135|         return None
  136|     return normalize_bar_ts(s)

### governance.identity_chain:verify_trade_lifecycle_bidirectional  (src/governance/identity_chain.py:229-259)
  229| def verify_trade_lifecycle_bidirectional(
  230|     trades: list[dict],
  231|     telemetry: list[dict],
  232| ) -> tuple[str, str]:
  233|     life = _lifecycle_records(telemetry)
  234|     bad = []
  235|     by_cid: dict[str, int] = {}
  236|     for r in life:
  237|         cid = str(r.get("candidate_id") or "")
  238|         by_cid[cid] = by_cid.get(cid, 0) + 1
  239|     seen: dict[str, int] = {}
  240|     for i, t in enumerate(trades):
  241|         cid = str(t.get("candidate_id") or "")
  242|         if not cid:
  243|             bad.append(f"trades.csv[{i}] missing candidate_id (trade_id={t.get('trade_id')})")
  244|             continue
  245|         seen[cid] = seen.get(cid, 0) + 1
  246|     for cid, n in sorted(seen.items()):
  247|         if n > 1:
  248|             bad.append(f"trades.csv candidate_id {cid!r} duplicated {n}x in trades")
  249|         if by_cid.get(cid, 0) != 1:
  250|             bad.append(
  251|                 f"trades.csv candidate_id {cid!r} -> lifecycle rows = "
  252|                 f"{by_cid.get(cid, 0)} (expected exactly 1)"
  253|             )
  254|     for cid, n in sorted(by_cid.items()):
  255|         if n > 1:
  256|             bad.append(f"lifecycle candidate_id {cid!r} duplicated {n}x")
  257|     if bad:
  258|         return FAIL, "; ".join(bad[:8])
  259|     return PASS, f"{len(trades)} trades.csv rows each map to exactly one lifecycle row"

### governance.identity_chain:verify_strict_accepted_resolution  (src/governance/identity_chain.py:277-356)
  277| def verify_strict_accepted_resolution(
  278|     trades: list[dict],
  279|     telemetry: list[dict],
  280|     layer_rows: Optional[list[dict]],
  281|     run_manifest: Optional[dict] = None,
  282| ) -> tuple[str, str]:
  283|     if layer_rows is None:
  284|         return SKIP, "no layer-trace input supplied"
  285|     life = _lifecycle_records(telemetry)
  286|     accepted = [r for r in life if r.get("death_reason") == "ACCEPTED"]
  287|     by_trade_id: dict[str, list[dict]] = {}
  288|     for t in trades:
  289|         by_trade_id.setdefault(str(t.get("trade_id") or ""), []).append(t)
  290|     # `layer_rows` may be the SHARED cross-run trace file (layer_trace.py has no per-run
  291|     # rotation yet) and `trade_id` is minted per-run, not globally unique — scope the L8
  292|     # lookup to THIS run's own layer-trace id. F-101: the telemetry envelope's `run_id`
  293|     # (the canonical/ReportWriter id) and the layer-trace subsystem's own `run_id` are TWO
  294|     # DIFFERENT strings for the same physical run, not joinable by equality — so prefer the
  295|     # authoritative `run_manifest.json["layer_trace_id"]` pointer; fall back to telemetry's
  296|     # own `run_id` only when no manifest was supplied (matches the golden fixture, which
  297|     # mints one shared id for both).
  298|     _lt_id = str((run_manifest or {}).get("layer_trace_id") or "")
  299|     if not _lt_id:
  300|         _lt_id = next((str(r.get("run_id")) for r in telemetry if r.get("run_id")), "")
  301|     l8_by_tid: dict[str, list[dict]] = {}
  302|     for r in layer_rows:
  303|         if (r.get("layer") == "L8" and r.get("trade_id")
  304|                 and str(r.get("run_id") or "") == _lt_id):
  305|             l8_by_tid.setdefault(str(r.get("trade_id")), []).append(r)
  306|     vetoed = _post_commit_vetoed(layer_rows, _lt_id)
  307|     bad = []
  308|     tested = 0
  309|     n_vetoed = 0
  310|     for r in accepted:
  311|         tid = str(r.get("trade_id") or "")
  312|         if not tid:
  313|             continue   # I2 already fails; don't double-report
  314|         if tid in vetoed:
  315|             n_vetoed += 1
  316|             if by_trade_id.get(tid) or l8_by_tid.get(tid):
  317|                 bad.append(
  318|                     f"ACCEPTED.trade_id {tid!r}: vetoed post-commit (L5 REJECT) yet has "
  319|                     f"trades.csv rows={len(by_trade_id.get(tid, []))} L8 rows={len(l8_by_tid.get(tid, []))}"
  320|                 )
  321|             continue
  322|         bar_ts = _norm_ts(r.get("bar_ts"))
  323|         if bar_ts is None:
  324|             continue
  325|         tested += 1
  326|         inst = str(r.get("instrument") or "")
  327|         trades_rows = by_trade_id.get(tid, [])
  328|         if len(trades_rows) != 1:
  329|             bad.append(
  330|                 f"ACCEPTED.trade_id {tid!r}: trades.csv rows = {len(trades_rows)} (expected exactly 1)"
  331|             )
  332|             continue
  333|         tinst = str(trades_rows[0].get("instrument") or "")
  334|         if inst and tinst and inst != tinst:
  335|             bad.append(f"ACCEPTED.trade_id {tid!r}: instrument {inst!r} != trades.csv {tinst!r}")
  336|         if _norm_ts(trades_rows[0].get("opened_at")) != bar_ts:
  337|             bad.append(
  338|                 f"ACCEPTED.trade_id {tid!r}: lifecycle bar_ts {bar_ts} != "
  339|                 f"trades.csv opened_at {trades_rows[0].get('opened_at')}"
  340|             )
  341|         l8_rows = l8_by_tid.get(tid, [])
  342|         if len(l8_rows) != 1:
  343|             bad.append(f"ACCEPTED.trade_id {tid!r}: L8 rows = {len(l8_rows)} (expected exactly 1)")
  344|             continue
  345|         l8_ts = _norm_ts(l8_rows[0].get("bar_ts"))
  346|         if l8_ts != bar_ts:
  347|             bad.append(f"ACCEPTED.trade_id {tid!r}: L8 bar_ts {l8_ts} != lifecycle bar_ts {bar_ts}")
  348|         l8_inst = str(l8_rows[0].get("instrument") or "")
  349|         if inst and l8_inst and inst != l8_inst:
  350|             bad.append(f"ACCEPTED.trade_id {tid!r}: instrument {inst!r} != L8 {l8_inst!r}")
  351|     if bad:
  352|         return FAIL, "; ".join(bad[:8])
  353|     return PASS, (
  354|         f"all {tested} ACCEPTED trade_ids resolve to trades.csv AND L8 on the same bar_ts"
  355|         + (f"; {n_vetoed} vetoed post-commit (L5 REJECT evidence, absent from ledger)" if n_vetoed else "")
  356|     )

### governance.identity_chain:_post_commit_vetoed  (src/governance/identity_chain.py:263-274)
  263| def _post_commit_vetoed(layer_rows: list[dict], lt_id: str) -> set[str]:
  264|     """trade_ids CRT committed (lifecycle ACCEPTED) that a backtest post-commit gate then vetoed
  265|     (drift / Phase-5 / EngineRunner) — evidenced ONLY by an L5 `REJECT` row carrying that
  266|     trade_id in THIS run. Such a trade legitimately has no trades.csv row and no L8 row; without
  267|     this set I5/I6 FAILed every run that had a veto (k23 lt_20260924_194133, CRT-0024). A veto
  268|     with no L5 row is still a FAIL — the exemption needs evidence, never inference."""
  269|     return {
  270|         str(r.get("trade_id"))
  271|         for r in layer_rows
  272|         if r.get("layer") == "L5" and r.get("status") == "REJECT" and r.get("trade_id")
  273|         and str(r.get("run_id") or "") == lt_id
  274|     }

### governance.identity_chain:verify_l8_set_closure  (src/governance/identity_chain.py:360-413)
  360| def verify_l8_set_closure(
  361|     trades: list[dict],
  362|     telemetry: list[dict],
  363|     layer_rows: Optional[list[dict]],
  364|     run_manifest: Optional[dict] = None,
  365| ) -> tuple[str, str]:
  366|     if layer_rows is None:
  367|         return SKIP, "no layer-trace input supplied"
  368|     life = _lifecycle_records(telemetry)
  369|     accepted_tids = {
  370|         str(r.get("trade_id") or "") for r in life if r.get("death_reason") == "ACCEPTED"
  371|     }
  372|     accepted_tids.discard("")
  373|     # Same layer-trace-id scoping as verify_strict_accepted_resolution (I5) — F-101: telemetry's
  374|     # `run_id` and the layer-trace subsystem's own `run_id` are different strings for the same
  375|     # run, so prefer the manifest's `layer_trace_id` pointer over telemetry's `run_id`.
  376|     _lt_id = str((run_manifest or {}).get("layer_trace_id") or "")
  377|     if not _lt_id:
  378|         _lt_id = next((str(r.get("run_id")) for r in telemetry if r.get("run_id")), "")
  379|     l8_tids = [
  380|         str(r.get("trade_id") or "")
  381|         for r in layer_rows
  382|         if r.get("layer") == "L8" and r.get("trade_id")
  383|         and str(r.get("run_id") or "") == _lt_id
  384|     ]
  385|     trade_tids = {str(t.get("trade_id") or "") for t in trades}
  386|     dup = {tid for tid in l8_tids if l8_tids.count(tid) > 1}
  387|     problems = []
  388|     # Post-commit vetoes (L5 REJECT evidence) leave the ledger by design: drop them from the
  389|     # ACCEPTED set, but they must then be absent from BOTH trades.csv and L8.
  390|     vetoed = _post_commit_vetoed(layer_rows, _lt_id) & accepted_tids
  391|     leaked = vetoed & (trade_tids | set(l8_tids))
  392|     if leaked:
  393|         problems.append(f"post-commit vetoed trade_ids still in trades.csv/L8: {sorted(leaked)}")
  394|     accepted_tids = accepted_tids - vetoed
  395|     if dup:
  396|         problems.append(f"duplicate L8 trade_ids: {sorted(dup)}")
  397|     if not l8_tids:
  398|         problems.append("no L8 trade rows recorded")
  399|     missing_in_trades = accepted_tids - trade_tids
  400|     if missing_in_trades:
  401|         problems.append(f"ACCEPTED trade_ids missing from trades.csv: {sorted(missing_in_trades)}")
  402|     l8_missing_birth = set(l8_tids) - accepted_tids
  403|     if l8_missing_birth:
  404|         problems.append(f"L8 trade_ids with no ACCEPTED lifecycle: {sorted(l8_missing_birth)}")
  405|     accepted_missing_l8 = accepted_tids - set(l8_tids)
  406|     if accepted_missing_l8:
  407|         problems.append(f"ACCEPTED trade_ids without an L8 birth row: {sorted(accepted_missing_l8)}")
  408|     if problems:
  409|         return FAIL, "; ".join(problems[:8])
  410|     return PASS, (
  411|         f"L8 set == ACCEPTED set ({len(accepted_tids)} trade_ids), all in trades.csv"
  412|         + (f"; {len(vetoed)} vetoed post-commit excluded on L5 evidence" if vetoed else "")
  413|     )

### governance.identity_chain:verify_label_provenance  (src/governance/identity_chain.py:417-455)
  417| def verify_label_provenance(
  418|     labels: list[dict],
  419|     corpus_sha256: Optional[str],
  420| ) -> tuple[str, str]:
  421|     if not labels:
  422|         return FAIL, "labels.csv supplied but has no rows"
  423|     cols = set(labels[0].keys())
  424|     missing = [c for c in ("dataset_hash", "label_run_id", "label_generated_utc") if c not in cols]
  425|     if missing:
  426|         return FAIL, f"labels.csv missing lineage columns: {missing}"
  427|     problems = []
  428|     hashes = set()
  429|     for i, r in enumerate(labels):
  430|         if not str(r.get("dataset_hash") or "").strip():
  431|             problems.append(f"labels[{i}] blank dataset_hash")
  432|         if not str(r.get("label_run_id") or "").strip():
  433|             problems.append(f"labels[{i}] blank label_run_id")
  434|         if not str(r.get("label_generated_utc") or "").strip():
  435|             problems.append(f"labels[{i}] blank label_generated_utc")
  436|         hashes.add(str(r.get("dataset_hash") or ""))
  437|         if not str(r.get("timestamp") or "").strip():
  438|             problems.append(f"labels[{i}] missing timestamp (bar clock)")
  439|         else:
  440|             try:
  441|                 normalize_bar_ts(r["timestamp"])
  442|             except ValueError as exc:
  443|                 problems.append(f"labels[{i}] unparseable timestamp: {exc}")
  444|     if len(hashes) > 1 and "" not in hashes:
  445|         problems.append(f"labels.csv mixes {len(hashes)} dataset_hashes: {sorted(hashes)[:4]}")
  446|     if corpus_sha256 and hashes and hashes != {corpus_sha256}:
  447|         problems.append(
  448|             f"labels dataset_hash {sorted(hashes)[:4]} != supplied corpus_sha256 {corpus_sha256[:16]}..."
  449|         )
  450|     if problems:
  451|         return FAIL, "; ".join(problems[:8])
  452|     return PASS, (
  453|         f"{len(labels)} label rows carry dataset_hash/label_run_id/label_generated_utc "
  454|         "and a parseable bar timestamp"
  455|     )
STUBS (callees outside this flow - signature + first docstring line only)
- governance.identity_spine:normalize_bar_ts  src/governance/identity_spine.py:131  `def normalize_bar_ts(value) -> str:`  - Canonicalize ANY timestamp dialect to UTC ``YYYY-MM-DD HH:MM:SS`` (str).
- governance.identity_chain:_lifecycle_records  src/governance/identity_chain.py:139  `def _lifecycle_records(telemetry: list[dict]) -> list[dict]:`
TRIVIAL (omitted, <= 4 lines): _decision_records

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


============================== PACKET B-0046 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0046 (tier B) - root governance.identity_chain:check_run
- Intended behaviour (spec):
  [governance.identity_chain] (authority: src/governance/identity_chain.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - identity_chain.py — the Phase 3 closed identity chain, 7-invariant fail-loud checker.
  - The single entry point that MECHANICALLY verifies the identity chain across the Spine journal (trades.csv), Oracle labeler (labels.csv), layer-trace (L8), journal, and engine telemetry (crt_telemetry.jsonl), all joined through the canonical bar-clock bridge.
  - INVARIANTS ---------- I1 telemetry_envelope_uniformity every crt_telemetry record carries non-empty run_id / instrument / timeframe / corpus_sha256. I2 accepted_lifecycle_completeness every CANDIDATE_LIFECYCLE row has candidate_id; every ACCEPTED row additionally has trade_id + bar_ts. I3 bridge_monotonicity DECISION_DISTANCE bar_ts is non-decreasing with candle_index; bar-identity rows are non-decreasing with bar_index (the clock never runs backwards). I4 trade_lifecycle_bidirectional every trades.csv candidate_id maps to EXACTLY ONE lifecycle row (missing or duplicated = FAIL). I5 strict_acc
  - SKIP semantics: an invariant whose input file was not supplied is recorded SKIP (graceful partial activation); FAIL is reserved for a real invariant violation and forces a non-zero CLI exit. Nothing here computes a market quantity — it only verifies identity joins.
  - Two verdict modes (``check_run(..., require_all=...)``): - default (``require_all=False``): a run is CLOSED iff no invariant FAILs. SKIP passes. This is the graceful-partial-activation mode for step-by-step wiring (e.g. telemetry-only) and is unchanged behavior. - strict (``require_all=True``): a run is CLOSED iff every invariant is PASS. A SKIP is treated as a violation. Use this once all five input streams are expected to be present — it is the only mode that actually proves the chain is closed end to end; the default mode proves only that nothing *checked* failed, which is a materially weak
  [governance.identity_spine] (authority: src/governance/identity_spine.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - identity_spine.py — the canonical bar-clock bridge + identity hierarchy (Phase 3).
  - The single authority that turns the four index dialects and four timestamp dialects of this repo's trace streams into ONE comparable clock: ``bar_open_ts``, feeding the frozen primary key::
  - (instrument, timeframe, bar_open_ts, corpus_sha256)
  - WHY THIS EXISTS --------------- Every stream in the identity chain names the same bar differently:
  - stream index alias timestamp alias bar_structure_snapshot bar_index, timestamp engine_candle_index layer_trace bar_idx bar_ts crt_telemetry candle_index bar_ts (additive, this phase) trades.csv (journal) candle_open opened_at bar_matrix / labeler _pos timestamp
  [governance.measurement_basis] (authority: src/governance/measurement_basis.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - measurement_basis.py — the declared measurement-basis vocabulary + comparator (CH-measurement-basis-declaration, Phase 3 of the identity-chain program).
  - WHY THIS EXISTS --------------- The join spine (``identity_spine.py`` / invariant I8) made a spine bar and an oracle label JOINABLE: both carry ``lt_id``/``trace_id``/``bar_open_ts``. Joinable is not comparable. Two rows can name the exact same bar and still be two different measurements, because the number on each was produced under a different ruler:
  - axis spine (trades.csv) labeler (labels.csv) cost_model_id stamped (CH-cost-model- absent (id lives only in a identity-stamp) sidecar manifest.json) tie_break absent stamped (labeler.py) reference_level absent partial (sl_geom column) walk_kernel implicit (backtest_ledger) implicit (multi_tp_walk) fill_model_id implicit (engine_intrabar) stamped (adverse-fill flag)
  - The repo already has a basis triple — ``identity.tokens.L5_BASIS = ("walk_kernel", "cost_model_id", "fill_model_id")`` — enforced against closed vocabularies. Its defect is that two of those three axes are COARSER than the quantities that actually move the number: ``walk_kernel`` does not distinguish ``tie_break`` (measured +0.0866R on 6.81% of units, SEM-017), and no axis distinguishes ``reference_level`` (moves ``risk_distance``, hence every R, SEM-017). So two L5 records can carry an IDENTICAL declared basis and still be non-comparable. That is this module's failure class: not "skipped != a
  - This module does not unify the rulers (that is deliberately deferred — see the plan's follow-up backlog item 1). It only names them precisely enough that two rows can be mechanically compared, and refuses comparison — rather than silently returning a number — whenever they are not the same ruler.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): verify_label_trace_resolution -> _l3_bar_open_ts_keys -> resolve_bar -> verify_basis_declaration [i] -> canonicalise -> basis_from_row -> can_compare
- Called from: governance.identity_chain:check_run, governance.measurement_basis:require_comparable, research.oracle.labeler:label_corpus, research.provenance:truth_standard_block, scripts.research.build_bar_matrix:_load_l3_map

CODE (only these functions are under review; STUBS are context only)
### governance.identity_chain:verify_label_trace_resolution  (src/governance/identity_chain.py:477-543)
  477| def verify_label_trace_resolution(
  478|     labels: list[dict],
  479|     layer_rows: Optional[list[dict]],
  480| ) -> tuple[str, str]:
  481|     """I8: every label row's (lt_id, bar_open_ts) resolves to an L3 row under that SAME
  482|     lt_id, `trace_id`'s embedded timestamp agrees with the row's own `bar_open_ts` (a
  483|     label whose two identity columns were copied from different bars must FAIL, not
  484|     silently join on whichever one looks parseable), and the file carries exactly one
  485|     lt_id (a silent cross-run merge is a violation, not a detail).
  486|     """
  487|     if layer_rows is None:
  488|         return SKIP, "no layer-trace input supplied"
  489|     if not labels:
  490|         return SKIP, "no labels supplied"
  491|     cols = set(labels[0].keys())
  492|     missing = [c for c in ("lt_id", "trace_id") if c not in cols]
  493|     if missing:
  494|         return FAIL, f"labels.csv missing join columns: {missing}"
  495| 
  496|     l3_keys = _l3_bar_open_ts_keys(layer_rows)
  497|     problems = []
  498|     lt_ids_seen: set[str] = set()
  499|     tested = 0
  500|     for i, r in enumerate(labels):
  501|         lt = str(r.get("lt_id") or "").strip()
  502|         tid = str(r.get("trace_id") or "").strip()
  503|         if not lt:
  504|             problems.append(f"labels[{i}] blank lt_id")
  505|             continue
  506|         if not tid:
  507|             problems.append(f"labels[{i}] blank trace_id")
  508|             continue
  509|         lt_ids_seen.add(lt)
  510|         bar_open_ts_raw = r.get("bar_open_ts") or r.get("timestamp")
  511|         if not str(bar_open_ts_raw or "").strip():
  512|             problems.append(f"labels[{i}] missing bar_open_ts/timestamp")
  513|             continue
  514|         try:
  515|             bar_open_ts = normalize_bar_ts(bar_open_ts_raw)
  516|         except ValueError as exc:
  517|             problems.append(f"labels[{i}] unparseable bar timestamp: {exc}")
  518|             continue
  519|         # trace_id = f"{run_id}:{instrument}:{bar_ts.isoformat()}" (runtime.layer_trace.
  520|         # make_trace_id). maxsplit=2 leaves the isoformat ts (itself colon-bearing) whole.
  521|         parts = tid.split(":", 2)
  522|         if len(parts) != 3 or parts[0] != lt:
  523|             problems.append(f"labels[{i}] trace_id {tid!r} does not start with its own lt_id {lt!r}")
  524|             continue
  525|         try:
  526|             tid_ts = normalize_bar_ts(parts[2])
  527|         except ValueError as exc:
  528|             problems.append(f"labels[{i}] trace_id {tid!r} timestamp component unparseable: {exc}")
  529|             continue
  530|         if tid_ts != bar_open_ts:
  531|             problems.append(
  532|                 f"labels[{i}] trace_id timestamp {tid_ts} != row bar_open_ts {bar_open_ts} "
  533|                 "(identity columns copied from different bars)"
  534|             )
  535|             continue
  536|         tested += 1
  537|         if (lt, bar_open_ts) not in l3_keys:
  538|             problems.append(f"labels[{i}] (lt_id={lt}, bar_open_ts={bar_open_ts}) has no L3 row")
  539|     if len(lt_ids_seen) > 1:
  540|         problems.append(f"labels.csv mixes {len(lt_ids_seen)} lt_ids: {sorted(lt_ids_seen)[:4]}")
  541|     if problems:
  542|         return FAIL, "; ".join(problems[:8])
  543|     return PASS, f"{tested} label rows resolve to an L3 row under their single lt_id {sorted(lt_ids_seen)}"

### governance.identity_chain:_l3_bar_open_ts_keys  (src/governance/identity_chain.py:459-474)
  459| def _l3_bar_open_ts_keys(layer_rows: list[dict]) -> set[tuple[str, str]]:
  460|     """(run_id, bar_open_ts) for every L3 row that resolves to a real bar.
  461| 
  462|     L3 is authoritative for this join: emitted exactly once per bar
  463|     (`runtime.backtest_v2`), the only layer carrying the engine's own state, and never
  464|     `NOT_REACHED`-conditional the way L4 is when `parent_crt` is disabled.
  465|     """
  466|     keys: set[tuple[str, str]] = set()
  467|     for r in layer_rows:
  468|         if r.get("layer") != "L3":
  469|             continue
  470|         pk = resolve_bar(r)
  471|         if pk is None:   # run-scoped row (bar_ts=None) — not a bar, never joins on one
  472|             continue
  473|         keys.add((str(r.get("run_id") or ""), pk[2]))
  474|     return keys

### governance.identity_spine:resolve_bar  (src/governance/identity_spine.py:181-207)
  181| def resolve_bar(
  182|     rec: dict,
  183|     *,
  184|     instrument: Optional[str] = None,
  185|     timeframe: Optional[str] = None,
  186|     corpus_sha256: Optional[str] = None,
  187| ) -> Optional[tuple]:
  188|     """Resolve one trace dict to its frozen-PK key ``(instrument, timeframe, bar_open_ts, corpus_sha256)``.
  189| 
  190|     First-present-alias for both the index and the timestamp field. Returns ``None`` for records
  191|     without a recognizable timestamp (e.g. run-scoped layer rows with bar_ts=None) — such a row
  192|     is NOT a bar and must never join on one. Raises ``ValueError`` when a timestamp IS present
  193|     but unparseable (fail-loud: a record that LOOKS like a bar must be a real bar).
  194|     """
  195|     ts_field = next(
  196|         (k for k in BAR_TS_ALIASES if rec.get(k) is not None and str(rec.get(k)).strip() != ""),
  197|         None,
  198|     )
  199|     if ts_field is None:
  200|         return None
  201|     bar_ts = normalize_bar_ts(rec[ts_field])
  202|     return (
  203|         str(rec.get("instrument") or instrument or ""),
  204|         str(rec.get("timeframe") or timeframe or "M15"),
  205|         bar_ts,
  206|         str(rec.get("corpus_sha256") or corpus_sha256 or ""),
  207|     )

### governance.identity_chain:verify_basis_declaration  (src/governance/identity_chain.py:547-613)
  547| def verify_basis_declaration(
  548|     labels: Optional[list[dict]],
  549|     trades: Optional[list[dict]],
  550| ) -> tuple[str, str]:
  551|     """I9: every outcome-bearing row's declared measurement basis is a REAL declaration,
  552|     and `measurement_basis.can_compare` never crashes on any pair of distinct bases
  553|     actually present in the supplied streams.
  554| 
  555|     Unlike I8, a single file may legitimately hold SEVERAL distinct bases — labels.csv
  556|     carries 4 arms (2 sl_geom x 2 tie_break) by design — so this invariant does NOT
  557|     require one basis per file. What it requires is that every row's five axes are a
  558|     REAL declaration: non-blank, a recognised (canonicalisable) spelling, and NOT an
  559|     explicit UNSTAMPED — a pre-change file that never stamped these columns at all is
  560|     exactly what SHOULD fail here, the same fail-closed shape I7/I8 already use for a
  561|     stale artifact.
  562| 
  563|     SCOPE NOTE: does not cross-reference a file's manifest.json arm-set declaration —
  564|     `check_run` has no manifest input wired for either stream. It verifies the ROWS
  565|     themselves, which is the surface `can_compare` and every downstream reader actually
  566|     consumes; cross-referencing the manifest is disclosed as unimplemented, not silently
  567|     skipped.
  568|     """
  569|     if not labels and not trades:
  570|         return SKIP, "no labels.csv or trades.csv input supplied"
  571|     problems: list[str] = []
  572|     tested = 0
  573|     bases_by_stream: dict[str, set] = {}
  574|     for stream_name, rows in (("labels", labels or []), ("trades", trades or [])):
  575|         if not rows:
  576|             continue
  577|         seen_bases = set()
  578|         for i, r in enumerate(rows):
  579|             row_ok = True
  580|             for axis in BASIS_AXES:
  581|                 raw = r.get(axis)
  582|                 if not str(raw or "").strip():
  583|                     problems.append(f"{stream_name}[{i}] blank {axis}")
  584|                     row_ok = False
  585|                     continue
  586|                 canon = canonicalise(axis, raw)
  587|                 if canon is None:
  588|                     problems.append(f"{stream_name}[{i}] unrecognised {axis} value {raw!r}")
  589|                     row_ok = False
  590|                 elif canon == UNSTAMPED:
  591|                     problems.append(f"{stream_name}[{i}] {axis} is explicitly UNSTAMPED")
  592|                     row_ok = False
  593|             tested += 1
  594|             if row_ok:
  595|                 seen_bases.add(basis_from_row(r))
  596|         bases_by_stream[stream_name] = seen_bases
  597| 
  598|     all_bases = [b for s in bases_by_stream.values() for b in s]
  599|     for i in range(len(all_bases)):
  600|         for j in range(i + 1, len(all_bases)):
  601|             try:
  602|                 verdict, _rationale = can_compare(all_bases[i], all_bases[j])
  603|             except Exception as exc:  # noqa: BLE001 — this crash IS the invariant violation
  604|                 problems.append(f"can_compare crashed on a real basis pair: {exc}")
  605|                 continue
  606|             if verdict not in _KNOWN_BASIS_VERDICTS:
  607|                 problems.append(f"can_compare returned an unrecognised verdict {verdict!r}")
  608|     if problems:
  609|         return FAIL, "; ".join(problems[:8])
  610|     return PASS, (
  611|         f"{tested} rows carry a real 5-axis basis; can_compare returns a named verdict "
  612|         f"on all {len(all_bases)} distinct bases present"
  613|     )

### governance.measurement_basis:canonicalise  (src/governance/measurement_basis.py:121-139)
  121| def canonicalise(axis: str, value) -> Optional[str]:
  122|     """Resolve any known spelling of ``value`` on ``axis`` to its ONE canonical member.
  123| 
  124|     Returns ``None`` — never a guess — when ``value`` is blank/absent or is not a
  125|     recognised spelling (canonical or aliased) on this axis. ``UNSTAMPED`` passed in
  126|     canonicalises to itself: it is a first-class declared value, not an unknown one.
  127|     """
  128|     if axis not in AXIS_VOCAB:
  129|         raise ValueError(f"canonicalise: unknown axis {axis!r} (expected one of {BASIS_AXES})")
  130|     if value is None:
  131|         return None
  132|     s = str(value).strip()
  133|     if not s:
  134|         return None
  135|     if s == UNSTAMPED:
  136|         return UNSTAMPED
  137|     if s in AXIS_VOCAB[axis]:
  138|         return s
  139|     return AXIS_ALIASES[axis].get(s)

### governance.measurement_basis:basis_from_row  (src/governance/measurement_basis.py:169-188)
  169| def basis_from_row(row: dict) -> Basis:
  170|     """Build a ``Basis`` from a CSV/dict row, canonicalising every axis.
  171| 
  172|     A blank, absent, or unrecognised value on any axis becomes ``UNSTAMPED`` — never
  173|     inferred, never defaulted to a plausible-looking guess. This is the single
  174|     fail-closed gate every producer (labeler, backtest) and every reader (``can_compare``,
  175|     invariant I9) shares, so "the value wasn't declared" and "the value doesn't parse"
  176|     are indistinguishable outcomes by design: both mean the row cannot be trusted.
  177|     """
  178|     values = {}
  179|     for axis in BASIS_AXES:
  180|         canon = canonicalise(axis, row.get(axis))
  181|         values[axis] = canon if canon is not None else UNSTAMPED
  182|     raw_floor = row.get("sl_refloored")
  183|     if raw_floor is None or str(raw_floor).strip() == "":
  184|         sl_refloored = None
  185|     else:
  186|         s = str(raw_floor).strip().lower()
  187|         sl_refloored = s in ("true", "1", "yes")
  188|     return Basis(sl_refloored=sl_refloored, **values)

### governance.measurement_basis:can_compare  (src/governance/measurement_basis.py:224-244)
  224| def can_compare(a: Basis, b: Basis) -> tuple[str, str]:
  225|     """Whether two rows' declared bases permit a numeric comparison between them.
  226| 
  227|     Never raises — this is a read-side analytic and a caller reading many rows must
  228|     not have one bad operand abort the whole pass. Returns ``(verdict, rationale)``;
  229|     ``ALLOW_SAME_BASIS`` is the only verdict under which comparing the two rows'
  230|     outcome numbers is licensed. Every other verdict names, by axis, why not.
  231|     """
  232|     for axis in BASIS_AXES:
  233|         av, bv = getattr(a, axis), getattr(b, axis)
  234|         if av == UNSTAMPED or bv == UNSTAMPED:
  235|             bad = "a" if av == UNSTAMPED else "b"
  236|             return DENY_UNSTAMPED_OPERAND, (
  237|                 f"{axis} is UNSTAMPED on operand {bad} — a basis is never inferred "
  238|                 "from a row that did not record it"
  239|             )
  240|     for axis, verdict, rationale in COMPARE_TABLE:
  241|         av, bv = getattr(a, axis), getattr(b, axis)
  242|         if av != bv:
  243|             return verdict, f"{axis} differs: {av!r} vs {bv!r} ({rationale})"
  244|     return ALLOW_SAME_BASIS, "all five axes agree"
STUBS (callees outside this flow - signature + first docstring line only)
- governance.identity_spine:normalize_bar_ts  src/governance/identity_spine.py:131  `def normalize_bar_ts(value) -> str:`  - Canonicalize ANY timestamp dialect to UTC ``YYYY-MM-DD HH:MM:SS`` (str).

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


============================== PACKET B-0047 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0047 (tier B) - root governance.identity_chain:check_run
- Intended behaviour (spec):
  [governance.identity_chain] (authority: src/governance/identity_chain.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - identity_chain.py — the Phase 3 closed identity chain, 7-invariant fail-loud checker.
  - The single entry point that MECHANICALLY verifies the identity chain across the Spine journal (trades.csv), Oracle labeler (labels.csv), layer-trace (L8), journal, and engine telemetry (crt_telemetry.jsonl), all joined through the canonical bar-clock bridge.
  - INVARIANTS ---------- I1 telemetry_envelope_uniformity every crt_telemetry record carries non-empty run_id / instrument / timeframe / corpus_sha256. I2 accepted_lifecycle_completeness every CANDIDATE_LIFECYCLE row has candidate_id; every ACCEPTED row additionally has trade_id + bar_ts. I3 bridge_monotonicity DECISION_DISTANCE bar_ts is non-decreasing with candle_index; bar-identity rows are non-decreasing with bar_index (the clock never runs backwards). I4 trade_lifecycle_bidirectional every trades.csv candidate_id maps to EXACTLY ONE lifecycle row (missing or duplicated = FAIL). I5 strict_acc
  - SKIP semantics: an invariant whose input file was not supplied is recorded SKIP (graceful partial activation); FAIL is reserved for a real invariant violation and forces a non-zero CLI exit. Nothing here computes a market quantity — it only verifies identity joins.
  - Two verdict modes (``check_run(..., require_all=...)``): - default (``require_all=False``): a run is CLOSED iff no invariant FAILs. SKIP passes. This is the graceful-partial-activation mode for step-by-step wiring (e.g. telemetry-only) and is unchanged behavior. - strict (``require_all=True``): a run is CLOSED iff every invariant is PASS. A SKIP is treated as a violation. Use this once all five input streams are expected to be present — it is the only mode that actually proves the chain is closed end to end; the default mode proves only that nothing *checked* failed, which is a materially weak
  [governance.identity_spine] (authority: src/governance/identity_spine.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - identity_spine.py — the canonical bar-clock bridge + identity hierarchy (Phase 3).
  - The single authority that turns the four index dialects and four timestamp dialects of this repo's trace streams into ONE comparable clock: ``bar_open_ts``, feeding the frozen primary key::
  - (instrument, timeframe, bar_open_ts, corpus_sha256)
  - WHY THIS EXISTS --------------- Every stream in the identity chain names the same bar differently:
  - stream index alias timestamp alias bar_structure_snapshot bar_index, timestamp engine_candle_index layer_trace bar_idx bar_ts crt_telemetry candle_index bar_ts (additive, this phase) trades.csv (journal) candle_open opened_at bar_matrix / labeler _pos timestamp
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): check_run -> read_jsonl -> read_trades_csv -> _read_labels -> verify_envelope_uniformity -> verify_lifecycle_completeness -> _lifecycle_records -> normalize_bar_ts
- Called from: governance.identity_chain:_norm_ts, governance.identity_chain:verify_l8_set_closure, governance.identity_chain:verify_label_provenance, governance.identity_chain:verify_label_trace_resolution, governance.identity_chain:verify_strict_accepted_resolution

CODE (only these functions are under review; STUBS are context only)
### governance.identity_chain:check_run  (src/governance/identity_chain.py:617-683)
  617| def check_run(
  618|     telemetry_path: "str | Path | None" = None,
  619|     trades_path: "str | Path | None" = None,
  620|     layer_trace_path: "str | Path | None" = None,
  621|     labels_path: "str | Path | None" = None,
  622|     bar_identity_path: "str | Path | None" = None,
  623|     corpus_sha256: Optional[str] = None,
  624|     require_all: bool = False,
  625|     run_manifest_path: "str | Path | None" = None,
  626| ) -> tuple[bool, list[Outcome]]:
  627|     """Run the seven invariants over the supplied stream files.
  628| 
  629|     Returns ``(all_pass, outcomes)``. A missing input file marks the invariants that need it
  630|     as SKIP (graceful partial activation, e.g. telemetry-only at step 3), while a present file
  631|     with a real violation FAILs. ``corpus_sha256`` lets I7 bind label rows to the run corpus.
  632| 
  633|     ``require_all`` selects the verdict mode (see module docstring): False (default) treats
  634|     SKIP as passing — ``all_pass`` is True iff no invariant FAILed. True treats SKIP as a
  635|     violation — ``all_pass`` is True iff every invariant is PASS. Either way, the returned
  636|     ``outcomes`` list is identical; only the aggregate verdict differs.
  637| 
  638|     ``run_manifest_path`` (optional): the per-run ``run_manifest.json`` written by
  639|     `ReportWriter`. F-101: its telemetry envelope's `run_id` and the layer-trace subsystem's
  640|     own `run_id` are different strings for the same run — I5/I6 use the manifest's
  641|     ``layer_trace_id`` to scope their L8 lookup to this run when supplied, falling back to
  642|     telemetry's own `run_id` otherwise.
  643|     """
  644|     telemetry = read_jsonl(telemetry_path) if telemetry_path else []
  645|     trades = read_trades_csv(trades_path) if trades_path else []
  646|     layer_rows = read_jsonl(layer_trace_path) if layer_trace_path else None
  647|     bar_identity = read_jsonl(bar_identity_path) if bar_identity_path else None
  648|     labels = read_jsonl(labels_path) if labels_path and str(labels_path).endswith(".jsonl") \
  649|         else _read_labels(labels_path)
  650|     run_manifest = (
  651|         json.loads(Path(run_manifest_path).read_text(encoding="utf-8"))
  652|         if run_manifest_path else None
  653|     )
  654| 
  655|     checks = (
  656|         ("I1", verify_envelope_uniformity(telemetry) if telemetry_path
  657|          else (SKIP, "no telemetry input")),
  658|         ("I2", verify_lifecycle_completeness(telemetry) if telemetry_path
  659|          else (SKIP, "no telemetry input")),
  660|         ("I3", verify_bridge_monotonicity(telemetry, bar_identity)
  661|          if (telemetry_path or bar_identity_path) else (SKIP, "no telemetry / bar-identity input")),
  662|         ("I4", verify_trade_lifecycle_bidirectional(trades, telemetry)
  663|          if (telemetry_path and trades_path) else (SKIP, "need telemetry + trades.csv")),
  664|         ("I5", verify_strict_accepted_resolution(trades, telemetry, layer_rows, run_manifest)
  665|          if (telemetry_path and trades_path) else (SKIP, "need telemetry + trades.csv")),
  666|         ("I6", verify_l8_set_closure(trades, telemetry, layer_rows, run_manifest)
  667|          if (telemetry_path and trades_path) else (SKIP, "need telemetry + trades.csv")),
  668|         ("I7", verify_label_provenance(labels, corpus_sha256)
  669|          if labels_path else (SKIP, "no labels.csv input")),
  670|         ("I8", verify_label_trace_resolution(labels, layer_rows)
  671|          if labels_path else (SKIP, "no labels.csv input")),
  672|         ("I9", verify_basis_declaration(
  673|             labels if labels_path else None, trades if trades_path else None)
  674|          if (labels_path or trades_path) else (SKIP, "no labels.csv or trades.csv input")),
  675|     )
  676|     outcomes = [
  677|         Outcome(inv, name, status, detail)
  678|         for inv, (status, detail) in checks
  679|         for name in (next(n for i, n in INVARIANTS if i == inv),)
  680|     ]
  681|     if require_all:
  682|         return all(o.status == PASS for o in outcomes), outcomes
  683|     return all(o.status != FAIL for o in outcomes), outcomes

### governance.identity_chain:read_jsonl  (src/governance/identity_chain.py:113-121)
  113| def read_jsonl(path: "str | Path") -> list[dict]:
  114|     rows = []
  115|     with Path(path).open(encoding="utf-8") as fh:
  116|         for line in fh:
  117|             line = line.strip()
  118|             if not line:
  119|                 continue
  120|             rows.append(json.loads(line))
  121|     return rows

### governance.identity_chain:verify_envelope_uniformity  (src/governance/identity_chain.py:151-159)
  151| def verify_envelope_uniformity(telemetry: list[dict]) -> tuple[str, str]:
  152|     bad = []
  153|     for i, r in enumerate(telemetry):
  154|         for key in ("run_id", "instrument", "timeframe", "corpus_sha256"):
  155|             if not str(r.get(key) or "").strip():
  156|                 bad.append(f"row[{i}] kind={r.get('kind')} missing/non-empty '{key}'")
  157|     if bad:
  158|         return FAIL, "; ".join(bad[:8])
  159|     return PASS, f"all {len(telemetry)} telemetry records carry the full identity envelope"

### governance.identity_chain:verify_lifecycle_completeness  (src/governance/identity_chain.py:162-184)
  162| def verify_lifecycle_completeness(telemetry: list[dict]) -> tuple[str, str]:
  163|     life = _lifecycle_records(telemetry)
  164|     bad = []
  165|     accepted = 0
  166|     for i, r in enumerate(life):
  167|         if not str(r.get("candidate_id") or "").strip():
  168|             bad.append(f"lifecycle[{i}] missing candidate_id")
  169|         if r.get("death_reason") == "ACCEPTED":
  170|             accepted += 1
  171|             for key in ("trade_id", "bar_ts"):
  172|                 if not str(r.get(key) or "").strip():
  173|                     bad.append(
  174|                         f"ACCEPTED lifecycle[{i}] candidate={r.get('candidate_id')} missing '{key}'"
  175|                     )
  176|             if not str(r.get("bar_ts") or "").strip():
  177|                 continue
  178|             try:
  179|                 normalize_bar_ts(r["bar_ts"])
  180|             except ValueError as exc:
  181|                 bad.append(f"ACCEPTED lifecycle[{i}] unparseable bar_ts: {exc}")
  182|     if bad:
  183|         return FAIL, "; ".join(bad[:8])
  184|     return PASS, f"{len(life)} lifecycle rows complete; {accepted} ACCEPTED rows carry trade_id + bar_ts"

### governance.identity_spine:normalize_bar_ts  (src/governance/identity_spine.py:131-178)
  131| def normalize_bar_ts(value) -> str:
  132|     """Canonicalize ANY timestamp dialect to UTC ``YYYY-MM-DD HH:MM:SS`` (str).
  133| 
  134|     Accepts ``datetime``, ISO-8601 strings, plain ``YYYY-MM-DD HH:MM:SS`` strings and numeric
  135|     epoch seconds. Comparisons and joins ALWAYS use the returned string, so two dialects differ
  136|     only in representation, never in meaning.
  137|     """
  138|     from datetime import datetime as _dt
  139| 
  140|     if value is None:
  141|         raise ValueError("normalize_bar_ts: None is not a bar timestamp")
  142|     if isinstance(value, (int, float)):
  143|         from datetime import timezone as _tz
  144|         return _dt.fromtimestamp(float(value), tz=_tz.utc).strftime(BAR_TS_FORMAT)
  145|     if isinstance(value, _dt):
  146|         if value.tzinfo is not None:
  147|             # CH-corpus-clock-contract-v1: a bar key is canonical UTC. Aware values used to be
  148|             # rendered in the MACHINE's local timezone (a machine-dependent key; epoch values
  149|             # were already UTC) — now UTC for every input form.
  150|             from datetime import timezone as _tz
  151|             return value.astimezone(_tz.utc).strftime(BAR_TS_FORMAT)
  152|         return value.strftime(BAR_TS_FORMAT)
  153|     if isinstance(value, str):
  154|         s = value.strip()
  155|         if s.endswith("Z"):
  156|             s = s[:-1]
  157|         try:
  158|             if "+" in s:
  159|                 aware = _dt.fromisoformat(s)
  160|                 if aware.tzinfo is not None:
  161|                     from datetime import timezone as _tz
  162|                     return aware.astimezone(_tz.utc).strftime(BAR_TS_FORMAT)
  163|             for fmt in ("%Y-%m-%d %H:%M:%S.%f", "%Y-%m-%d %H:%M:%S",
  164|                         "%Y-%m-%dT%H:%M:%S.%f", "%Y-%m-%dT%H:%M:%S"):
  165|                 try:
  166|                     return _dt.strptime(s, fmt).strftime(BAR_TS_FORMAT)
  167|                 except ValueError:
  168|                     continue
  169|         except ValueError:
  170|             pass
  171|         raise ValueError(
  172|             f"normalize_bar_ts: cannot parse {value!r} (expected datetime, ISO-8601, "
  173|             f"'YYYY-MM-DD HH:MM:SS' or epoch seconds)"
  174|         )
  175|     iso = getattr(value, "isoformat", None)      # numpy/pandas Timestamp fallback
  176|     if iso is not None:
  177|         return normalize_bar_ts(iso())
  178|     raise ValueError(f"normalize_bar_ts: unsupported type {type(value).__name__}")
STUBS (callees outside this flow - signature + first docstring line only)
- governance.identity_chain:verify_bridge_monotonicity  src/governance/identity_chain.py:187  `def verify_bridge_monotonicity(`  - The bar clock never runs backwards: emitted rows must be non-decreasing in bar_ts.
- governance.identity_chain:verify_trade_lifecycle_bidirectional  src/governance/identity_chain.py:229  `def verify_trade_lifecycle_bidirectional(`
- governance.identity_chain:verify_strict_accepted_resolution  src/governance/identity_chain.py:277  `def verify_strict_accepted_resolution(`
- governance.identity_chain:verify_l8_set_closure  src/governance/identity_chain.py:360  `def verify_l8_set_closure(`
- governance.identity_chain:verify_label_provenance  src/governance/identity_chain.py:417  `def verify_label_provenance(`
- governance.identity_chain:verify_label_trace_resolution  src/governance/identity_chain.py:477  `def verify_label_trace_resolution(`  - I8: every label row's (lt_id, bar_open_ts) resolves to an L3 row under that SAME
- governance.identity_chain:verify_basis_declaration  src/governance/identity_chain.py:547  `def verify_basis_declaration(`  - I9: every outcome-bearing row's declared measurement basis is a REAL declaration,
TRIVIAL (omitted, <= 4 lines): read_trades_csv, _read_labels, _lifecycle_records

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


============================== PACKET B-0048 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0048 (tier B) - root governance.identity_spine:index_field
- Intended behaviour (spec):
  [governance.identity_spine] (authority: src/governance/identity_spine.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - identity_spine.py — the canonical bar-clock bridge + identity hierarchy (Phase 3).
  - The single authority that turns the four index dialects and four timestamp dialects of this repo's trace streams into ONE comparable clock: ``bar_open_ts``, feeding the frozen primary key::
  - (instrument, timeframe, bar_open_ts, corpus_sha256)
  - WHY THIS EXISTS --------------- Every stream in the identity chain names the same bar differently:
  - stream index alias timestamp alias bar_structure_snapshot bar_index, timestamp engine_candle_index layer_trace bar_idx bar_ts crt_telemetry candle_index bar_ts (additive, this phase) trades.csv (journal) candle_open opened_at bar_matrix / labeler _pos timestamp
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): index_field -> is_frozen_pk_complete [i] -> stamp_telemetry_envelope [i]
- Called from: runtime.backtest_v2:BacktestRunner.run

CODE (only these functions are under review; STUBS are context only)
### governance.identity_spine:stamp_telemetry_envelope  (src/governance/identity_spine.py:220-244)
  220| def stamp_telemetry_envelope(
  221|     records: list[dict],
  222|     *,
  223|     run_id: str,
  224|     instrument: str,
  225|     timeframe: str = "M15",
  226|     corpus_sha256: str = "",
  227| ) -> list[dict]:
  228|     """Return the records with the uniform identity envelope stamped on each (invariant I1).
  229| 
  230|     The runner writes ONLY these stamped records to crt_telemetry.jsonl, so every telemetry
  231|     record — CANDIDATE_LIFECYCLE, DECISION_DISTANCE, RETEST_REPLAY, integrity events — carries
  232|     the frozen-PK components (instrument/timeframe/corpus_sha256) plus the canonical run_id,
  233|     making the file self-joining without reaching back into the runner.
  234|     """
  235|     return [
  236|         dict(
  237|             r,
  238|             run_id=run_id,
  239|             instrument=instrument,
  240|             timeframe=timeframe,
  241|             corpus_sha256=corpus_sha256,
  242|         )
  243|         for r in records
  244|     ]
TRIVIAL (omitted, <= 4 lines): index_field, is_frozen_pk_complete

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


============================== PACKET B-0049 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0049 (tier B) - root governance.jsonl_claim_catalog:Catalog.stream
- Intended behaviour (spec):
  [governance.jsonl_claim_catalog] (authority: src/governance/jsonl_claim_catalog.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - JSONL claim catalog — loader + admissibility over the PRIMARY CAN/CANNOT vocabulary.
  - Reads ``docs/governance/jsonl_claim_catalog.yaml`` (PRIMARY, hand-authored) and renders the GENERATED projection ``data/jsonl_claim_catalog.jsonl``. Same PRIMARY -> GENERATED discipline as ``governance.findings_export`` (CLAUDE.md machine-readable truth table): the YAML is the authority, the JSONL is regenerated and never hand-edited, and rendering twice is byte-identical.
  - This module answers *admissibility* only — "may this stream close this claim class?" It is deliberately NOT the grounder: ``ADMITTED`` is not ``GROUNDED``. ``SemanticGrounder.ground_jsonl`` (PR-2) layers the per-class extra checks on top and owns the final status.
  - SCOPE (CLAUDE.md §6.5): advisory. Cataloguing a stream neither identifies it nor grants it authority. ``catalog_stream_status`` is the identity-contract §11 census label and is NEVER an ``identity.check.CheckResult.status`` — the two vocabularies are named apart on purpose.
  - Schema doc: ``docs/reference/schemas.md`` §9.15. Spec: ``docs/governance/JSONL_CLAIM_SURFACE.md``.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): Catalog.stream -> Catalog.records [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### governance.jsonl_claim_catalog:Catalog.records  (src/governance/jsonl_claim_catalog.py:175-181)
  175|     def records(self) -> list[dict]:
  176|         """Flat GENERATED records in a stable order: streams, then classes, then joins."""
  177|         out: list[dict] = []
  178|         out.extend({"record_kind": "stream", **row} for row in self.streams)
  179|         out.extend({"record_kind": "claim_class", **row} for row in self.claim_classes)
  180|         out.extend({"record_kind": "forbidden_join", **row} for row in self.forbidden_joins)
  181|         return out
TRIVIAL (omitted, <= 4 lines): Catalog.stream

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

