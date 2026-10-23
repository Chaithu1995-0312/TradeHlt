
============================== PACKET B-0025 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0025 (tier B) - root data_ingestion.ohlcv_schema:resolve_ohlcv_column_indices
- Intended behaviour (spec):
  [data_ingestion.ohlcv_schema] (authority: src/data_ingestion/ohlcv_schema.py module docstring)
  - Single source of truth for the historical-data column contract: six mandatory fields, no defaults, no auto-generation, no column substitution, no zero/one-fill.
  - Missing column, or NaN / non-numeric / negative volume / inconsistent high-low values, is a schema violation and must fail fast.
  - Three phases: PRESENCE (six columns exist), INTEGRITY (no NaN, volume >= 0, high/low consistent), PROVENANCE (require_reviewed_clock).
  - parse_ohlcv_timestamp accepts only OHLCV_DATE_FORMATS (the %d/%m/%Y %H:%M entry is day-first); an unparseable timestamp is a schema violation.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): resolve_ohlcv_column_indices
- Called from: runtime.backtest_v2:CandleLoader.stream

CODE (only these functions are under review; STUBS are context only)
### data_ingestion.ohlcv_schema:resolve_ohlcv_column_indices  (src/data_ingestion/ohlcv_schema.py:119-168)
  119| def resolve_ohlcv_column_indices(
  120|     fieldnames: Iterable[str], *, source: str = "Historical dataset"
  121| ) -> dict:
  122|     """SSOT column-index resolver for row-streaming OHLCV loaders (B1).
  123| 
  124|     Returns a dict of canonical field -> 0-based column index:
  125|         {'open': i, 'high': i, 'low': i, 'close': i, 'volume': i, **ts}
  126|     where ``ts`` is EITHER ``{'timestamp': i}`` (a single timestamp column) OR
  127|     ``{'date': i, 'time': i}`` (a split pair the caller must concatenate).
  128| 
  129|     Enforces the same two contracts the loader used to enforce piecemeal:
  130|       * no duplicate headers (``require_unique_ohlcv_headers``);
  131|       * all six mandatory columns present, a split date+time pair satisfying "timestamp"
  132|         (``require_ohlcv_columns``).
  133|     Raises ``ValueError`` on either violation — the streaming loader converts nothing to a
  134|     silent skip. Header matching is case-insensitive after strip, via the shared alias tables,
  135|     so ``tick_volume`` / ``Open`` / ``TickVol`` all resolve without a second table to maintain.
  136|     """
  137|     headers = [str(h).strip() for h in fieldnames]
  138|     require_unique_ohlcv_headers(headers, source=source)
  139|     lower_to_idx = {h.lower(): idx for idx, h in enumerate(headers)}
  140| 
  141|     def _find(aliases: Iterable[str]) -> Optional[int]:
  142|         for alias in aliases:
  143|             if alias in lower_to_idx:
  144|                 return lower_to_idx[alias]
  145|         return None
  146| 
  147|     out: dict = {}
  148|     for field in ("open", "high", "low", "close", "volume"):
  149|         idx = _find(OHLCV_HEADER_ALIASES[field])
  150|         if idx is not None:
  151|             out[field] = idx
  152| 
  153|     # Timestamp: a single column wins; otherwise a split date+time pair (both required).
  154|     ts_single = _find(OHLCV_TIMESTAMP_SINGLE_ALIASES)
  155|     if ts_single is not None:
  156|         out["timestamp"] = ts_single
  157|     else:
  158|         d_idx = _find(OHLCV_TIMESTAMP_SPLIT_ALIASES["date"])
  159|         t_idx = _find(OHLCV_TIMESTAMP_SPLIT_ALIASES["time"])
  160|         if d_idx is not None and t_idx is not None:
  161|             out["date"] = d_idx
  162|             out["time"] = t_idx
  163| 
  164|     resolved = set(out)
  165|     if "date" in out and "time" in out:
  166|         resolved.add("timestamp")   # the split pair satisfies the mandatory timestamp column
  167|     require_ohlcv_columns(resolved, source=source)
  168|     return out
STUBS (callees outside this flow - signature + first docstring line only)
- data_ingestion.ohlcv_schema:require_unique_ohlcv_headers  src/data_ingestion/ohlcv_schema.py:208  `def require_unique_ohlcv_headers(`  - Raise ValueError if any header (case-insensitive, after strip) appears
- data_ingestion.ohlcv_schema:require_ohlcv_columns  src/data_ingestion/ohlcv_schema.py:243  `def require_ohlcv_columns(`  - Raise ValueError if any of the six mandatory columns is absent.

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
_find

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


============================== PACKET B-0028 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0028 (tier B) - root data_ingestion.xauusd_phase1_candidate:is_phase1_candidate_path
- Intended behaviour (spec):
  [data_ingestion.xauusd_phase1_candidate] (authority: src/data_ingestion/xauusd_phase1_candidate.py module docstring; docs/governance/xauusd_m15_phase1_frozen_candidate.json)
  - Fail-closed identity verification of the frozen XAUUSD M15 Phase-1 candidate; scope freeze only (not AUTHORITATIVE / VALIDATED / ECONOMICALLY_ADMISSIBLE).
  - Drift of path, hash, row count or time range versus the frozen JSON is a hard failure; Phase-1 validation paths must call require_phase1_frozen_candidate / verify_phase1_frozen_candidate before treating bytes as the candidate.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): is_phase1_candidate_path -> authority_status_note [i]
- Called from: scripts.research.certify_xauusd_corpus:certify, scripts.research.qualify_xauusd:run, scripts.research.run_h_g001_001_sweep_veto:run

CODE (only these functions are under review; STUBS are context only)
### data_ingestion.xauusd_phase1_candidate:is_phase1_candidate_path  (src/data_ingestion/xauusd_phase1_candidate.py:189-197)
  189| def is_phase1_candidate_path(path: Path | str) -> bool:
  190|     """True iff path normalizes to the frozen candidate relative path."""
  191|     p = Path(path)
  192|     try:
  193|         rel = p.as_posix().replace("\\", "/")
  194|     except Exception:
  195|         rel = str(path).replace("\\", "/")
  196|     target = PHASE1_PHYSICAL_PATH.as_posix()
  197|     return rel == target or rel.endswith("/" + target)

### data_ingestion.xauusd_phase1_candidate:authority_status_note  (src/data_ingestion/xauusd_phase1_candidate.py:265-273)
  265| def authority_status_note() -> str:
  266|     """Machine/human note: frozen candidate is not production-authoritative."""
  267|     return (
  268|         f"status={PHASE1_STATUS}; "
  269|         f"NOT AUTHORITATIVE / NOT VALIDATED / NOT APPROVED / NOT ECONOMICALLY_ADMISSIBLE; "
  270|         f"path={PHASE1_PHYSICAL_PATH.as_posix()}; "
  271|         f"sha256={PHASE1_SHA256}; "
  272|         f"range={PHASE1_START.isoformat()}..{PHASE1_END.isoformat()}"
  273|     )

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


============================== PACKET B-0127 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0127 (tier B) - root identity.store:IdentityStore.close
- Intended behaviour (spec):
  [identity] (authority: src/identity/{check,store,hashes,query,certify}.py module docstrings; docs/governance/CANONICAL_LAYER_IDENTITY_CONTRACT.md, STORAGE_PRESERVATION_CONTRACT.md, PHYSICAL_STORAGE_ARCHITECTURE.md (all CLOSED/FROZEN v1.0.0); CLAUDE.md invariant RECOMPUTE != RECOVER)
  - Identity Check is the ONLY legal load path; hash comparison uses caller-supplied Class A snapshot bytes, never HEAD declarations.
  - A missing cost_model_id / fill_model_id / walk_kernel is UNIDENTIFIED, never a default.
  - Store is append-only; the writer will not emit a Class B record without the Class A snapshot the Identity Check requires; the reader returns PRESERVED records only.
  - Identity hash algorithms are frozen in the identity contract, not imported from HEAD schema.
  - Query joins are field equality of copied primary keys after Identity Check; no recompute of L1/L2 from L0, no folding occupancy from events, no import of feature_pipeline / encoder / crt_engine.
  - certify.py is SHADOW XAUUSD certification only: write-time producers may run there, query-time uses IdentityQuery only; not production, grants no G001.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): IdentityStore.close -> IdentityStore.scan [i] -> IdentityStore.read -> IdentityStore._binding_for -> IdentityStore.get_snapshot
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### identity.store:IdentityStore.close  (src/identity/store.py:204-210)
  204|     def close(self) -> None:
  205|         for fh in self._record_fhs.values():
  206|             fh.close()
  207|         self._record_fhs.clear()
  208|         if self._bindings_fh is not None:
  209|             self._bindings_fh.close()
  210|             self._bindings_fh = None

### identity.store:IdentityStore.scan  (src/identity/store.py:212-231)
  212|     def scan(self, layer: str) -> list[CheckResult]:
  213|         """Every stored record, each passed through Identity Check. Failures are not omitted silently;
  214|         they remain UNIDENTIFIED / MISMATCH / INCOMPLETE and carry no payload as identified.
  215|         """
  216|         fh = self._record_fhs.get(layer)
  217|         if fh is not None:
  218|             fh.flush()
  219|         if self._bindings_fh is not None:
  220|             self._bindings_fh.flush()
  221|         path = self._layer_path(layer)
  222|         if not path.is_file():
  223|             return []
  224|         out: list[CheckResult] = []
  225|         with path.open(encoding="utf-8") as fh:
  226|             for line in fh:
  227|                 if not line.strip():
  228|                     continue
  229|                 rec = json.loads(line)
  230|                 out.append(self.read(layer, rec))
  231|         return out

### identity.store:IdentityStore.read  (src/identity/store.py:184-198)
  184|     def read(self, layer: str, record: Mapping[str, Any]) -> CheckResult:
  185|         """Load only through Identity Check. Missing snapshots ⇒ UNIDENTIFIED, never HEAD fill."""
  186|         bound = self._binding_for(layer, record)
  187|         snaps: dict[str, bytes] = {}
  188|         for kind, digest in bound.items():
  189|             blob = self.get_snapshot(digest)
  190|             if blob is None:
  191|                 return CheckResult(
  192|                     status=STATUS_UNIDENTIFIED,
  193|                     layer=layer,
  194|                     reasons=(f"bound snapshot {kind} hash {digest} not on disk",),
  195|                     record=None,
  196|                 )
  197|             snaps[kind] = blob
  198|         return identity_check(layer, record, snapshots=snaps)

### identity.store:IdentityStore.get_snapshot  (src/identity/store.py:107-116)
  107|     def get_snapshot(self, digest: str) -> bytes | None:
  108|         cached = self._snap_cache.get(digest)
  109|         if cached is not None:
  110|             return cached
  111|         p = self.objects / digest
  112|         if not p.is_file():
  113|             return None
  114|         blob = p.read_bytes()
  115|         self._snap_cache[digest] = blob
  116|         return blob
STUBS (callees outside this flow - signature + first docstring line only)
- identity.store:IdentityStore._layer_path  src/identity/store.py:90  `def _layer_path(self, layer: str) -> Path:`
- identity.check:identity_check  src/identity/check.py:72  `def identity_check(`  - Store→Load→Identity Check. snapshots keyed by kind (corpus/feature_order/states/topology).
- identity.store:_pk_tuple  src/identity/store.py:17  `def _pk_tuple(layer: str, record: Mapping[str, Any]) -> tuple:`
TRIVIAL (omitted, <= 4 lines): IdentityStore._binding_for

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


============================== PACKET B-0256 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0256 (tier B) - root research.measurement.trade_lifecycle_engine:measure
- Intended behaviour (spec):
  [research.measurement] (authority: forward_walk.py / metrics.py / trade_lifecycle_engine.py module docstrings; F-022, F-082, F-088)
  - forward_walk receives ONLY bars strictly after the signal entry bar; every supplied bar must have .index > signal.entry_index or ValueError (no lookahead).
  - Tie-break when one bar touches both trailing stop and TP: the stop (SL) wins, unless the stop has already trailed past TP, in which case TP is honoured. Effective tie-break is SL-FIRST (F-088).
  - forward_walk is GROSS geometry; with AdverseFill (SEM-016) a stop gapped through fills at the adverse price (worse than -1R), default behaviour (no AdverseFill) stays bit-identical (F-082).
  - EdgeAggregator computes only measurable fields (win rate, profit factor, expectancy, MFE/MAE, continuation, time-to-failure, drawdown) from Outcomes; it is quarantined research telemetry and must not feed promotion/validation decisions.
  - TradeLifecycleEngine is emit-only: it wraps scanner._simulate (trail_mult=0.5), forward_walk(intrabar_fixed) and six frozen joint states; mismatch between them is state membership, not an error; it does not invent exit semantics.
  - opportunity outcome/rr fields are a DETECTION stream, not realized truth; realized truth is derived via the governing exit (F-022).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): joint_state_id -> LifecycleMeasurement.to_dict [i]
- Called from: research.measurement.trade_lifecycle_engine:measure

CODE (only these functions are under review; STUBS are context only)
### research.measurement.trade_lifecycle_engine:joint_state_id  (src/research/measurement/trade_lifecycle_engine.py:46-57)
   46| def joint_state_id(y_scanner: str, y_oracle: str) -> str:
   47|     ys, yo = _norm_terminal(y_scanner), _norm_terminal(y_oracle)
   48|     if ys == yo:
   49|         state = f"BOTH_{ys}"
   50|     else:
   51|         state = f"JOINT_STATE_{ys}_{yo}"
   52|     if state not in JOINT_STATES:
   53|         # Census-closed set: surface rather than invent a seventh state.
   54|         raise ValueError(
   55|             f"joint state {state} outside MC-JOINT-01 frozen set {sorted(JOINT_STATES)}"
   56|         )
   57|     return state
STUBS (callees outside this flow - signature + first docstring line only)
- research.measurement.trade_lifecycle_engine:_norm_terminal  src/research/measurement/trade_lifecycle_engine.py:35  `def _norm_terminal(outcome: str) -> str:`
TRIVIAL (omitted, <= 4 lines): LifecycleMeasurement.to_dict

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


============================== PACKET B-0253 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0253 (tier B) - root research.measurement.mt00:Probe.as_dict
- Intended behaviour (spec):
  [research.measurement] (authority: forward_walk.py / metrics.py / trade_lifecycle_engine.py module docstrings; F-022, F-082, F-088)
  - forward_walk receives ONLY bars strictly after the signal entry bar; every supplied bar must have .index > signal.entry_index or ValueError (no lookahead).
  - Tie-break when one bar touches both trailing stop and TP: the stop (SL) wins, unless the stop has already trailed past TP, in which case TP is honoured. Effective tie-break is SL-FIRST (F-088).
  - forward_walk is GROSS geometry; with AdverseFill (SEM-016) a stop gapped through fills at the adverse price (worse than -1R), default behaviour (no AdverseFill) stays bit-identical (F-082).
  - EdgeAggregator computes only measurable fields (win rate, profit factor, expectancy, MFE/MAE, continuation, time-to-failure, drawdown) from Outcomes; it is quarantined research telemetry and must not feed promotion/validation decisions.
  - TradeLifecycleEngine is emit-only: it wraps scanner._simulate (trail_mult=0.5), forward_walk(intrabar_fixed) and six frozen joint states; mismatch between them is state membership, not an error; it does not invent exit semantics.
  - opportunity outcome/rr fields are a DETECTION stream, not realized truth; realized truth is derived via the governing exit (F-022).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): Probe.as_dict -> Mt00Report.failing [i] -> Mt00Report.inconclusive [i] -> Mt00Report.as_dict [i] -> sha256_bytes [i] -> main [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### research.measurement.mt00:Mt00Report.as_dict  (src/research/measurement/mt00.py:92-109)
   92|     def as_dict(self) -> dict[str, Any]:
   93|         counts = {k: sum(1 for p in self.probes if p.outcome == k)
   94|                   for k in (PASS, FAIL, INCONCLUSIVE)}
   95|         return {
   96|             "schema": "mt00_report/1",
   97|             "status": self.verdict,
   98|             "contract_id": self.contract_id,
   99|             "authority": "research",
  100|             "economic_claims_allowed": False,
  101|             "note": (
  102|                 "E-MT-00 clean-path only. mt00 PASS is ONE of four E4 clauses; E-MT-01 matrix "
  103|                 "coverage is a separate program and economic admissibility is not granted here."
  104|             ),
  105|             "counts": counts,
  106|             "failing_probes": self.failing,
  107|             "inconclusive_probes": self.inconclusive,
  108|             "probes": [p.as_dict() for p in self.probes],
  109|         }

### research.measurement.mt00:main  (src/research/measurement/mt00.py:569-590)
  569| def main(argv: list[str] | None = None) -> int:
  570|     import argparse
  571| 
  572|     ap = argparse.ArgumentParser(description="E-MT-00 clean-path runner for a sealed MC-* instance")
  573|     ap.add_argument("contract", help="path to the sealed MC-*.json instance")
  574|     ap.add_argument("--out", default=None, help="write the mt00 report here (default: the "
  575|                                                 "contract's declared mt00_report_path)")
  576|     args = ap.parse_args(argv)
  577| 
  578|     report = run_mt00(args.contract)
  579|     doc = load_contract(args.contract)
  580|     out = args.out or (doc.get("evidence_artifacts") or {}).get("mt00_report_path")
  581|     if out:
  582|         write_report(report, _ROOT / out if not Path(out).is_absolute() else out)
  583| 
  584|     print(f"{report.contract_id}: mt00={report.verdict}")
  585|     for p in report.probes:
  586|         if p.outcome != PASS:
  587|             print(f"  {p.outcome:12s} {p.probe_id}: {p.detail}")
  588|     print(f"  economic_claims_allowed={seal_verdict(report.verdict, 'UNRUN')} "
  589|           f"(mt01_matrix_coverage=UNRUN, 0/27 probes)")
  590|     return 0 if report.verdict != V_FAIL else 1
STUBS (callees outside this flow - signature + first docstring line only)
- research.measurement.mt00:run_mt00  src/research/measurement/mt00.py:534  `def run_mt00(contract_path: Path | str, root: Path = _ROOT) -> Mt00Report:`  - Evaluate E-MT-00 clean-path probes for one sealed instance. Never mutates the contract.
- research.measurement.mt00:load_contract  src/research/measurement/mt00.py:123  `def load_contract(path: Path | str) -> dict:`
- research.measurement.mt00:write_report  src/research/measurement/mt00.py:558  `def write_report(report: Mt00Report, out_path: Path | str) -> Path:`
- research.measurement.mt00:seal_verdict  src/research/measurement/mt00.py:549  `def seal_verdict(mt00: str, mt01_matrix_coverage: str) -> bool:`  - The charter's E4 seal. Returns whether economic claims are admissible.
TRIVIAL (omitted, <= 4 lines): Probe.as_dict, Mt00Report.failing, Mt00Report.inconclusive, sha256_bytes

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.as_dict[10], ?.sha256[2]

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


============================== PACKET B-0251 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0251 (tier B) - root research.clean_labels.builder:build_dataset
- Intended behaviour (spec):
  [research.measurement] (authority: forward_walk.py / metrics.py / trade_lifecycle_engine.py module docstrings; F-022, F-082, F-088)
  - forward_walk receives ONLY bars strictly after the signal entry bar; every supplied bar must have .index > signal.entry_index or ValueError (no lookahead).
  - Tie-break when one bar touches both trailing stop and TP: the stop (SL) wins, unless the stop has already trailed past TP, in which case TP is honoured. Effective tie-break is SL-FIRST (F-088).
  - forward_walk is GROSS geometry; with AdverseFill (SEM-016) a stop gapped through fills at the adverse price (worse than -1R), default behaviour (no AdverseFill) stays bit-identical (F-082).
  - EdgeAggregator computes only measurable fields (win rate, profit factor, expectancy, MFE/MAE, continuation, time-to-failure, drawdown) from Outcomes; it is quarantined research telemetry and must not feed promotion/validation decisions.
  - TradeLifecycleEngine is emit-only: it wraps scanner._simulate (trail_mult=0.5), forward_walk(intrabar_fixed) and six frozen joint states; mismatch between them is state membership, not an error; it does not invent exit semantics.
  - opportunity outcome/rr fields are a DETECTION stream, not realized truth; realized truth is derived via the governing exit (F-022).
  [research.clean_labels] (authority: src/research/clean_labels/builder.py module docstring; F-022)
  - Governing path truth is research.measurement.forward_walk(exit_model=intrabar_fixed) and horizon_excursion; stream fields (opportunities.jsonl outcome/rr) are diagnostics only (F-022).
  - Builds TradeNet Bernoulli heads and Envelope continuous targets from the same unit population as the episodes detection projector (geometry extraction mirrors clean_labels.builder._geometry).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): forward_walk -> _stop_fill_price -> _result -> horizon_excursion [i] -> _bars_to_mfe [i] -> _stream_diag [i] -> _unit_id [i] -> _compute_agreement [i]
- Called from: research.clean_labels.builder:build_dataset, research.clean_labels.builder:label_one_unit, research.episodes.policy:PolicyEvaluator.evaluate, research.exit_grid:net_rr, research.forensics:collect_records
KNOWN (already recorded - do NOT re-report these):
- F-076: 9 SMC primitives (order block, FVG, breaker, mitigation, PDH/PDL, EQH/EQL, CHoCH) are now canonical features — schema 39→48 (v4.0→v5.0), all
- F-082: The XAUUSD research cost model was ~11x too punitive AND its stop fills were free — two opposite instrument defects, both now measured again
- F-088: Every outcome-bearing result in this repository's history was measured on a different trade object than the one production actually trades —

CODE (only these functions are under review; STUBS are context only)
### research.measurement.forward_walk:forward_walk  (src/research/measurement/forward_walk.py:80-238)
   80| def forward_walk(
   81|     signal: Signal,
   82|     future: Sequence,            # bars strictly after entry_index; each has .high/.low/.close/.index
   83|     *,
   84|     max_forward: int = 40,
   85|     trail_mult: float = 0.5,
   86|     exit_model: str = "intrabar_fixed",
   87|     adverse_fill: "AdverseFill | None" = None,
   88|     tie_break: str = "production",
   89| ) -> Outcome:
   90|     """Forward-walk `future` bars; return a measured Outcome.
   91| 
   92|     `tie_break="observable_only"` (opt-in, intrabar_fixed only): a bar touching both the
   93|     stop and the target is NOT ordered -- the walk returns an `ambiguous` Outcome carrying
   94|     both branches (`rr_band`), because OHLC cannot say which came first. A later bar never
   95|     removes that ambiguity. Default "production" is the historical SL-first path, unchanged.
   96| 
   97|     Exit geometry is intrabar high/low touch with a conservative SL-before-TP tie-break
   98|     in BOTH modes (matches `CRTEngine._intrabar_trigger_price` / the governed spine truth).
   99| 
  100|     Args:
  101|         signal: the candidate event. SL/TP are derived from its ATR multiples.
  102|         future: ordered bars AFTER the entry bar (index strictly > signal.entry_index).
  103|         max_forward: cap on bars simulated (timeout horizon).
  104|         trail_mult: trailing-stop activation distance as a fraction of risk_distance
  105|             (used only when exit_model == "trailing").
  106|         exit_model: "intrabar_fixed" (GOVERNING truth — fixed SL + TP, intrabar wick touch,
  107|             no ratchet); "trailing" (opt-in legacy — stop ratchets toward price); or
  108|             "close_only" (MEASURE-ONLY forensic bound — fixed SL/TP triggered only when
  109|             bar.close crosses the level, never a wick touch; the optimistic counterfactual).
  110|         adverse_fill: SEM-016. When None (default) a triggered stop fills exactly at its
  111|             level, so a fixed-stop SL_HIT is exactly -1.000R however far the bar gapped
  112|             through it — the historical behaviour, preserved bit-identically. When supplied,
  113|             the stop fills at the bar OPEN if the bar gapped past the level, otherwise at
  114|             level +/- `stop_slippage`. TP is never adjusted: a resting limit order does not
  115|             fill better than its level.
  116|     """
  117|     direction = signal.direction
  118|     entry = signal.entry
  119|     risk_distance = signal.sl_atr_mult * signal.atr
  120|     reward_distance = signal.tp_atr_mult * signal.atr
  121| 
  122|     if risk_distance <= 0:
  123|         raise ValueError(f"forward_walk: non-positive risk_distance ({risk_distance})")
  124|     if direction not in ("long", "short"):
  125|         raise ValueError(f"forward_walk: bad direction '{direction}'")
  126|     if exit_model not in ("intrabar_fixed", "trailing", "close_only"):
  127|         raise ValueError(f"forward_walk: bad exit_model '{exit_model}'")
  128|     if tie_break not in ("production", "observable_only"):
  129|         raise ValueError(f"forward_walk: bad tie_break '{tie_break}'")
  130|     observable = tie_break == "observable_only"
  131|     if observable and exit_model != "intrabar_fixed":
  132|         raise ValueError("forward_walk: tie_break='observable_only' requires exit_model='intrabar_fixed'")
  133| 
  134|     if direction == "long":
  135|         sl = entry - risk_distance
  136|         tp = entry + reward_distance
  137|     else:
  138|         sl = entry + risk_distance
  139|         tp = entry - reward_distance
  140| 
  141|     trail_dist = trail_mult * risk_distance
  142|     trail_stop = sl            # starts at original SL price
  143|     peak = entry               # most favorable price seen
  144|     mfe = 0.0                  # max favorable excursion (price units, >= 0)
  145|     mae = 0.0                  # max adverse excursion (price units, <= 0)
  146|     duration = 0
  147|     time_to_tp: int | None = None
  148| 
  149|     bars = list(future)[:max_forward]
  150| 
  151|     for i, bar in enumerate(bars):
  152|         # No-lookahead guard: forward bars must come strictly after the entry bar.
  153|         if not hasattr(bar, "index") or bar.index <= signal.entry_index:
  154|             raise ValueError(
  155|                 f"forward_walk lookahead: bar index {getattr(bar, 'index', None)} "
  156|                 f"<= entry_index {signal.entry_index}"
  157|             )
  158| 
  159|         high = float(bar.high)
  160|         low = float(bar.low)
  161|         duration = i + 1
  162| 
  163|         close = float(bar.close)
  164|         if direction == "long":
  165|             peak = max(peak, high)
  166|             if exit_model == "trailing" and peak >= entry + trail_dist:
  167|                 trail_stop = max(trail_stop, peak - trail_dist)
  168|             unrealized_hi = high - entry
  169|             unrealized_lo = low - entry
  170|             # close_only: trigger on the bar CLOSE crossing the level (optimistic bound,
  171|             # measure-only). intrabar_fixed/trailing: trigger on the wick touch (governing).
  172|             if exit_model == "close_only":
  173|                 sl_hit = close <= trail_stop
  174|                 tp_hit = close >= tp
  175|             else:
  176|                 sl_hit = low <= trail_stop
  177|                 tp_hit = high >= tp
  178|         else:
  179|             peak = min(peak, low)
  180|             if exit_model == "trailing" and peak <= entry - trail_dist:
  181|                 trail_stop = min(trail_stop, peak + trail_dist)
  182|             unrealized_hi = entry - low
  183|             unrealized_lo = entry - high
  184|             if exit_model == "close_only":
  185|                 sl_hit = close >= trail_stop
  186|                 tp_hit = close <= tp
  187|             else:
  188|                 sl_hit = high >= trail_stop
  189|                 tp_hit = low <= tp
  190| 
  191|         if unrealized_hi > mfe:
  192|             mfe = unrealized_hi
  193|         if unrealized_lo < mae:
  194|             mae = unrealized_lo
  195|         if tp_hit and time_to_tp is None:
  196|             time_to_tp = duration
  197| 
  198|         if observable and sl_hit and tp_hit:
  199|             # Competing touches: order unobservable. Report both branches; invent no winner.
  200|             fill = _stop_fill_price(bar, trail_stop, direction, adverse_fill)
  201|             rr_sl = ((fill - entry) if direction == "long" else (entry - fill)) / risk_distance
  202|             rr_tp = reward_distance / risk_distance
  203|             lo_rr, hi_rr = min(rr_sl, rr_tp), max(rr_sl, rr_tp)
  204|             sl_is_min = rr_sl <= rr_tp
  205|             base = _result(signal, "SL_HIT" if sl_is_min else "TP_HIT", lo_rr, mfe, mae,
  206|                            duration, time_to_tp, duration if sl_is_min else None, risk_distance)
  207|             return dataclasses.replace(base, ambiguous=True,
  208|                                        rr_band=(round(lo_rr, 4), round(hi_rr, 4)))
  209| 
  210|         if sl_hit:
  211|             # If the trail has moved past TP, price crossed TP first — honour TP.
  212|             trail_past_tp = (
  213|                 (direction == "long" and trail_stop >= tp)
  214|                 or (direction == "short" and trail_stop <= tp)
  215|             )
  216|             if trail_past_tp:
  217|                 rr = reward_distance / risk_distance
  218|                 return _result(signal, "TP_HIT", rr, mfe, mae, duration,
  219|                                time_to_tp, None, risk_distance)
  220|             fill = _stop_fill_price(bar, trail_stop, direction, adverse_fill)
  221|             rr = ((fill - entry) if direction == "long" else (entry - fill)) / risk_distance
  222|             return _result(signal, "SL_HIT", rr, mfe, mae, duration,
  223|                            time_to_tp, duration, risk_distance)
  224| 
  225|         if tp_hit:
  226|             rr = reward_distance / risk_distance
  227|             return _result(signal, "TP_HIT", rr, mfe, mae, duration,
  228|                            time_to_tp, None, risk_distance)
  229| 
  230|     # Timeout: mark-to-last-close.
  231|     if not bars:
  232|         unrealized = 0.0
  233|     else:
  234|         last_close = float(bars[-1].close)
  235|         unrealized = (last_close - entry) if direction == "long" else (entry - last_close)
  236|     rr = unrealized / risk_distance
  237|     return _result(signal, "TIMEOUT", rr, mfe, mae, duration,
  238|                    time_to_tp, None, risk_distance)

### research.measurement.forward_walk:_stop_fill_price  (src/research/measurement/forward_walk.py:55-77)
   55| def _stop_fill_price(bar, stop: float, direction: str, adverse: "AdverseFill | None") -> float:
   56|     """Price at which a triggered stop actually fills.
   57| 
   58|     Returns `stop` unchanged when `adverse` is None — the historical behaviour, and
   59|     the reason the default path stays bit-identical.
   60|     """
   61|     if adverse is None:
   62|         return stop
   63|     if adverse.model_gaps:
   64|         open_ = getattr(bar, "open", None)
   65|         if open_ is None:
   66|             # Fail closed. Silently skipping gap modelling would reintroduce exactly
   67|             # the optimism this parameter exists to remove.
   68|             raise ValueError(
   69|                 "forward_walk(adverse_fill=...) with model_gaps=True requires bars carrying "
   70|                 "`.open`; this bar has none. Pass model_gaps=False to price slippage only."
   71|             )
   72|         open_ = float(open_)
   73|         if direction == "long" and open_ <= stop:
   74|             return open_
   75|         if direction == "short" and open_ >= stop:
   76|             return open_
   77|     return stop - adverse.stop_slippage if direction == "long" else stop + adverse.stop_slippage

### research.measurement.forward_walk:_result  (src/research/measurement/forward_walk.py:414-427)
  414| def _result(signal: Signal, outcome: str, rr: float, mfe: float, mae: float,
  415|             duration: int, time_to_tp: int | None, time_to_failure: int | None,
  416|             risk_distance: float) -> Outcome:
  417|     return Outcome(
  418|         signal=signal,
  419|         outcome=outcome,
  420|         rr_achieved=round(float(rr), 4),
  421|         mfe=round(float(mfe), 6),
  422|         mae=round(float(mae), 6),
  423|         duration_candles=duration,
  424|         time_to_tp=time_to_tp,
  425|         time_to_failure=time_to_failure,
  426|         reached_1r=mfe >= risk_distance,   # favorable excursion reached 1R before exit
  427|     )

### research.measurement.forward_walk:horizon_excursion  (src/research/measurement/forward_walk.py:362-411)
  362| def horizon_excursion(signal: Signal, future: Sequence, *, max_forward: int = 40) -> dict:
  363|     """[forensics Layer-2] EXIT-AGNOSTIC max favorable/adverse excursion over the horizon.
  364| 
  365|     Unlike `forward_walk`, this NEVER exits on SL/TP — it walks the full `max_forward` bars and
  366|     measures raw price geometry in R (÷ risk_distance). It isolates the information in the ENTRY
  367|     from the exit policy: a path that would have hit SL at bar 8 but later runs to +2.5R reports
  368|     mfe_r≈2.5 / reached_2r=True. Same no-lookahead contract as `forward_walk`.
  369| 
  370|     Returns mfe_r, mae_r, reached_{0.5,1,1.5,2,3}r, favorable_first (+1R before −0.5R adverse),
  371|     and bars_to_first_1r (1-based bar index of the first +1R, or None)."""
  372|     direction = signal.direction
  373|     entry = signal.entry
  374|     risk = signal.sl_atr_mult * signal.atr
  375|     if risk <= 0:
  376|         raise ValueError(f"horizon_excursion: non-positive risk_distance ({risk})")
  377|     if direction not in ("long", "short"):
  378|         raise ValueError(f"horizon_excursion: bad direction '{direction}'")
  379| 
  380|     mfe = 0.0
  381|     mae = 0.0
  382|     bars_to_first_1r: int | None = None
  383|     first_adverse_05_bar: int | None = None
  384|     for i, bar in enumerate(list(future)[:max_forward]):
  385|         if not hasattr(bar, "index") or bar.index <= signal.entry_index:
  386|             raise ValueError(
  387|                 f"horizon_excursion lookahead: bar index {getattr(bar, 'index', None)} "
  388|                 f"<= entry_index {signal.entry_index}")
  389|         high, low = float(bar.high), float(bar.low)
  390|         if direction == "long":
  391|             fav, adv = high - entry, low - entry
  392|         else:
  393|             fav, adv = entry - low, entry - high
  394|         if fav > mfe:
  395|             mfe = fav
  396|         if adv < mae:
  397|             mae = adv
  398|         if bars_to_first_1r is None and fav >= risk:          # mfe_r >= 1.0
  399|             bars_to_first_1r = i + 1
  400|         if first_adverse_05_bar is None and adv <= -0.5 * risk:  # mae_r <= -0.5
  401|             first_adverse_05_bar = i + 1
  402| 
  403|     mfe_r, mae_r = mfe / risk, mae / risk
  404|     favorable_first = bars_to_first_1r is not None and (
  405|         first_adverse_05_bar is None or bars_to_first_1r <= first_adverse_05_bar)
  406|     return {
  407|         "mfe_r": round(mfe_r, 4), "mae_r": round(mae_r, 4),
  408|         "reached_0_5r": mfe_r >= 0.5, "reached_1r": mfe_r >= 1.0,
  409|         "reached_1_5r": mfe_r >= 1.5, "reached_2r": mfe_r >= 2.0, "reached_3r": mfe_r >= 3.0,
  410|         "favorable_first": favorable_first, "bars_to_first_1r": bars_to_first_1r,
  411|     }

### research.clean_labels.builder:_bars_to_mfe  (src/research/clean_labels/builder.py:217-225)
  217| def _bars_to_mfe(direction: str, entry: float, future: Sequence, mfe_price: float) -> int | None:
  218|     if mfe_price <= 0:
  219|         return None
  220|     for i, bar in enumerate(future):
  221|         high, low = float(bar.high), float(bar.low)
  222|         fav = (high - entry) if direction == "long" else (entry - low)
  223|         if fav + 1e-12 >= mfe_price:
  224|             return i + 1
  225|     return None

### research.clean_labels.builder:_stream_diag  (src/research/clean_labels/builder.py:200-214)
  200| def _stream_diag(rec: dict, risk: float) -> dict[str, Any]:
  201|     outcome = str(rec.get("outcome") or rec.get("exit_reason") or "").upper()
  202|     mfe = rec.get("mfe")
  203|     survives = None
  204|     if _finite(mfe) and risk > 0:
  205|         survives = 1.0 if float(mfe) >= risk else 0.0
  206|     return {
  207|         "stream_outcome": outcome,
  208|         "stream_y_tp1": 1.0 if outcome in _TP1_STREAM else 0.0,
  209|         "stream_y_tp2": 1.0 if outcome in _TP2_STREAM else 0.0,
  210|         "stream_y_survives_be": survives,
  211|         "stream_mfe": float(mfe) if _finite(mfe) else None,
  212|         "stream_mae": float(rec["mae"]) if _finite(rec.get("mae")) else None,
  213|         "stream_rr_achieved": float(rec["rr_achieved"]) if _finite(rec.get("rr_achieved")) else None,
  214|     }

### research.clean_labels.builder:_compute_agreement  (src/research/clean_labels/builder.py:433-463)
  433| def _compute_agreement(rows: list[dict]) -> dict[str, Any]:
  434|     if not rows:
  435|         return {"n": 0}
  436|     n = len(rows)
  437|     agree_tp1 = sum(
  438|         1
  439|         for r in rows
  440|         if r["diagnostics"]["stream_y_tp1"] == r["y_tp1"]
  441|     )
  442|     agree_surv = 0
  443|     n_surv = 0
  444|     for r in rows:
  445|         s = r["diagnostics"]["stream_y_survives_be"]
  446|         if s is None:
  447|             continue
  448|         n_surv += 1
  449|         if s == r["y_survives_be"]:
  450|             agree_surv += 1
  451|     return {
  452|         "n": n,
  453|         "agree_tp1_rate": round(agree_tp1 / n, 6),
  454|         "agree_survives_be_rate": round(agree_surv / n_surv, 6) if n_surv else None,
  455|         "n_survives_comparable": n_surv,
  456|         "clean_base_rates": {
  457|             "y_tp1": round(sum(r["y_tp1"] for r in rows) / n, 6),
  458|             "y_tp2": round(sum(r["y_tp2"] for r in rows) / n, 6),
  459|             "y_survives_be": round(sum(r["y_survives_be"] for r in rows) / n, 6),
  460|             "y_expired_timeout": round(sum(r["y_expired_timeout"] for r in rows) / n, 6),
  461|         },
  462|         "note": "Stream agreement is diagnostic (F-022). Primary y is path-derived.",
  463|     }
STUBS (callees outside this flow - signature + first docstring line only)
- research.clean_labels.builder:_finite  src/research/clean_labels/builder.py:137  `def _finite(x: Any) -> bool:`
TRIVIAL (omitted, <= 4 lines): _unit_id

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
research.contracts.Outcome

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

