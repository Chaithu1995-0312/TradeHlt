
============================== PACKET C-0142 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0142 (tier C) - root multi_llm.turn_ledger:_now_iso
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _now_iso -> TurnRecord.to_dict [i] -> TurnLedger.verify [i] -> TurnLedger.load -> TurnRecord.from_dict
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### multi_llm.turn_ledger:TurnLedger.verify  (src/multi_llm/turn_ledger.py:209-223)
  209|     def verify(self) -> list[str]:
  210|         """Re-hash each stored verbatim response vs the ledger. Returns problem strings ([] = clean)."""
  211|         problems: list[str] = []
  212|         for rec in self.load():
  213|             if not rec.response_ref:
  214|                 problems.append(f"{rec.turn_id}: no response_ref")
  215|                 continue
  216|             f = self.root / rec.response_ref
  217|             if not f.exists():
  218|                 problems.append(f"{rec.turn_id}: verbatim file missing ({rec.response_ref})")
  219|                 continue
  220|             actual = _sha256_short(f.read_text(encoding="utf-8"))
  221|             if actual != rec.response_hash:
  222|                 problems.append(f"{rec.turn_id}: response_hash mismatch (tampered/lost)")
  223|         return problems
STUBS (callees outside this flow - signature + first docstring line only)
- multi_llm.turn_ledger:_sha256_short  src/multi_llm/turn_ledger.py:41  `def _sha256_short(text: str) -> str:`
- utils.jsonl_writer:read_jsonl  src/utils/jsonl_writer.py:37  `def read_jsonl(path: "Path | str") -> list[dict]:`  - Read all well-formed JSON lines from *path*. Missing file -> []. Skips blank/corrupt lines.
TRIVIAL (omitted, <= 4 lines): _now_iso, TurnRecord.to_dict, TurnLedger.load, TurnRecord.from_dict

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


============================== PACKET C-0143 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0143 (tier C) - root multi_llm.turn_ledger:TurnLedger.append
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): TurnLedger.append -> _canon_actor -> TurnLedger.default_cycle_id -> parse_handoff_block -> _bullets -> _sha256_short -> append_jsonl
- Called from: governance.framework_registry:FrameworkRegistry.append, governance.hypothesis_registry:HypothesisRegistry.append, governance.script_registry:ScriptRegistry.append, multi_llm.turn_ledger:TurnLedger.verify

CODE (only these functions are under review; STUBS are context only)
### multi_llm.turn_ledger:TurnLedger.append  (src/multi_llm/turn_ledger.py:141-202)
  141|     def append(
  142|         self,
  143|         *,
  144|         actor: str,
  145|         response_text: str,
  146|         story_id: str = "",
  147|         cycle_id: Optional[str] = None,
  148|         parent_turn_id: str = "",
  149|         model_version: str = "",
  150|         context_fingerprint: str = "",
  151|         pack_ref: str = "",
  152|         prompt_text: str = "",
  153|     ) -> TurnRecord:
  154|         actor = _canon_actor(actor)
  155|         cycle_id = cycle_id or self.default_cycle_id()
  156|         env = make_event_envelope(
  157|             event_type=EventType.LLM_TURN, instrument="", source=actor, payload={},
  158|             parent_event_id="",
  159|         )
  160|         # seq = ledger-wide append position (monotonic ACROSS processes, unlike generation).
  161|         seq = len(read_jsonl(self.ledger_path)) + 1
  162|         turn_id = f"t{seq:05d}_{env['event_id']}"
  163| 
  164|         # Verbatim storage — the no-loss guarantee.
  165|         cycle_dir = self.turns_dir / cycle_id
  166|         cycle_dir.mkdir(parents=True, exist_ok=True)
  167|         resp_file = cycle_dir / f"{turn_id}__{actor}.md"
  168|         resp_file.write_text(response_text, encoding="utf-8")
  169|         response_ref = resp_file.relative_to(self.root).as_posix()
  170| 
  171|         prompt_ref = ""
  172|         if prompt_text:
  173|             prompt_file = cycle_dir / f"{turn_id}__{actor}.prompt.md"
  174|             prompt_file.write_text(prompt_text, encoding="utf-8")
  175|             prompt_ref = prompt_file.relative_to(self.root).as_posix()
  176| 
  177|         parsed = parse_handoff_block(response_text)
  178|         rec = TurnRecord(
  179|             turn_id=turn_id,
  180|             seq=seq,
  181|             event_id=env["event_id"],
  182|             generation=env["generation"],
  183|             ts=env["timestamp"],
  184|             cycle_id=cycle_id,
  185|             actor=actor,
  186|             story_id=story_id,
  187|             model_version=model_version,
  188|             parent_turn_id=parent_turn_id,
  189|             prompt_ref=prompt_ref,
  190|             response_ref=response_ref,
  191|             context_fingerprint=context_fingerprint,
  192|             pack_ref=pack_ref,
  193|             current_task=parsed["current_task"],
  194|             next_actor=parsed["next_actor"],
  195|             confirmation=parsed["confirmation"],
  196|             decisions=parsed["decisions"],
  197|             open_questions=parsed["open_questions"],
  198|             prompt_hash=_sha256_short(prompt_text) if prompt_text else "",
  199|             response_hash=_sha256_short(response_text),
  200|         )
  201|         append_jsonl(self.ledger_path, rec.to_dict())  # durable: raises on failure
  202|         return rec

### multi_llm.turn_ledger:parse_handoff_block  (src/multi_llm/turn_ledger.py:62-94)
   62| def parse_handoff_block(text: str) -> dict:
   63|     """Lenient parse of the §3 block. Returns structured fields; never raises."""
   64|     # Capture each LABEL: <value...> up to the next known label or EOF.
   65|     labels_re = "|".join(_BLOCK_LABELS)
   66|     pat = re.compile(
   67|         rf"^\s*({labels_re})\s*:\s*(.*?)(?=^\s*(?:{labels_re})\s*:|\Z)",
   68|         re.IGNORECASE | re.MULTILINE | re.DOTALL,
   69|     )
   70|     found: dict[str, str] = {}
   71|     for m in pat.finditer(text):
   72|         found[m.group(1).upper()] = m.group(2).strip()
   73| 
   74|     # next_actor: explicit NEXT_ACTOR wins, else scan FOR_NEXT_MODEL for a role token.
   75|     next_actor = ""
   76|     for key in ("NEXT_ACTOR", "FOR_NEXT_MODEL", "PROMPT_FOR_NEXT_MODEL"):
   77|         val = found.get(key, "")
   78|         for token in re.findall(r"[A-Za-z]+", val):
   79|             if token.lower() in _ROLE_LOOKUP:
   80|                 next_actor = _ROLE_LOOKUP[token.lower()]
   81|                 break
   82|         if next_actor:
   83|             break
   84| 
   85|     decisions = _bullets(found.get("DECISIONS") or found.get("CONTEXT_DELTA", ""))
   86|     open_questions = _bullets(found.get("OPEN_QUESTIONS", ""))
   87|     return {
   88|         "current_task": found.get("CURRENT_TASK", "").splitlines()[0] if found.get("CURRENT_TASK") else "",
   89|         "context_delta": found.get("CONTEXT_DELTA", ""),
   90|         "next_actor": next_actor,
   91|         "confirmation": found.get("CONFIRMATION", "").splitlines()[0] if found.get("CONFIRMATION") else "",
   92|         "decisions": decisions,
   93|         "open_questions": open_questions,
   94|     }

### multi_llm.turn_ledger:_bullets  (src/multi_llm/turn_ledger.py:53-59)
   53| def _bullets(text: str) -> list[str]:
   54|     out = []
   55|     for ln in text.splitlines():
   56|         s = ln.strip().lstrip("-*").strip()
   57|         if s:
   58|             out.append(s)
   59|     return out

### utils.jsonl_writer:append_jsonl  (src/utils/jsonl_writer.py:23-34)
   23| def append_jsonl(path: "Path | str", record: dict, *, fail_silent: bool = False) -> None:
   24|     """Append one JSON record as a line to *path* (creating parent dirs)."""
   25|     p = Path(path)
   26|     try:
   27|         p.parent.mkdir(parents=True, exist_ok=True)
   28|         with p.open("a", encoding="utf-8") as fh:
   29|             fh.write(json.dumps(record, ensure_ascii=False, default=str) + "\n")
   30|     except Exception as exc:  # noqa: BLE001
   31|         if fail_silent:
   32|             logger.debug("append_jsonl: write failed (non-blocking): %s", exc)
   33|             return
   34|         raise
STUBS (callees outside this flow - signature + first docstring line only)
- events.event_fabric:make_event_envelope  src/events/event_fabric.py:119  `def make_event_envelope(`  - Create a canonical event envelope.
- utils.jsonl_writer:read_jsonl  src/utils/jsonl_writer.py:37  `def read_jsonl(path: "Path | str") -> list[dict]:`  - Read all well-formed JSON lines from *path*. Missing file -> []. Skips blank/corrupt lines.
TRIVIAL (omitted, <= 4 lines): _canon_actor, TurnLedger.default_cycle_id, _sha256_short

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


============================== PACKET C-0144 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0144 (tier C) - root replay.replay_drift_governor:ReplayDriftGovernor.__init__
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): ReplayDriftGovernor.__init__ -> ReplayDriftGovernor.audit [i] -> ReplayDriftGovernor._audit_inner -> ReplayDriftGovernor._write_audit_event
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### replay.replay_drift_governor:ReplayDriftGovernor.__init__  (src/replay/replay_drift_governor.py:91-101)
   91|     def __init__(
   92|         self,
   93|         max_staleness_days:      float = 60.0,
   94|         staleness_pct_threshold: float = 0.70,
   95|         concentration_threshold: float = 0.80,
   96|         contamination_threshold: float = 0.90,
   97|     ) -> None:
   98|         self._max_staleness  = max_staleness_days
   99|         self._stale_thresh   = staleness_pct_threshold
  100|         self._conc_thresh    = concentration_threshold
  101|         self._contam_thresh  = contamination_threshold

### replay.replay_drift_governor:ReplayDriftGovernor.audit  (src/replay/replay_drift_governor.py:103-121)
  103|     def audit(self, replay_engine: object) -> DriftReport:
  104|         """
  105|         Audit a ReplayMemoryEngine instance and return a DriftReport.
  106| 
  107|         Also writes a DRIFT_AUDIT event to logs/drift_audit.jsonl.
  108| 
  109|         Parameters
  110|         ----------
  111|         replay_engine : ReplayMemoryEngine (already loaded, or will be empty-safe)
  112| 
  113|         Returns
  114|         -------
  115|         DriftReport — always valid, never raises.
  116|         """
  117|         try:
  118|             return self._audit_inner(replay_engine)
  119|         except Exception as exc:
  120|             logger.warning("ReplayDriftGovernor.audit() failed (fail-open): %s", exc)
  121|             return DriftReport(clean=True, alerts=["audit_error"])

### replay.replay_drift_governor:ReplayDriftGovernor._audit_inner  (src/replay/replay_drift_governor.py:125-241)
  125|     def _audit_inner(self, replay_engine: object) -> DriftReport:
  126|         records       = getattr(replay_engine, "_records",       [])
  127|         cluster_stats = getattr(replay_engine, "_cluster_stats", {})
  128| 
  129|         # Empty memory — not an error, just note it
  130|         if not records:
  131|             report = DriftReport(clean=True, alerts=["empty_replay_memory"])
  132|             self._write_audit_event(report, n_records=0, n_clusters=0)
  133|             return report
  134| 
  135|         alerts: List[str] = []
  136|         n = len(records)
  137| 
  138|         # ── 1. Cluster entropy ─────────────────────────────────────────────────
  139|         cluster_counts: dict[int, int] = {}
  140|         for rec in records:
  141|             cid = rec.cluster_id
  142|             cluster_counts[cid] = cluster_counts.get(cid, 0) + 1
  143| 
  144|         k = len(cluster_counts)
  145|         entropy = 0.0
  146|         for count in cluster_counts.values():
  147|             p = count / n
  148|             if p > 0:
  149|                 entropy -= p * math.log2(p + 1e-12)
  150|         max_entropy = math.log2(max(k, 2))
  151|         norm_cluster_entropy = entropy / max_entropy if max_entropy > 0 else 0.0
  152| 
  153|         if norm_cluster_entropy < 0.20:
  154|             alerts.append(f"low_cluster_entropy={norm_cluster_entropy:.3f}")
  155| 
  156|         # ── 2. Concentration ───────────────────────────────────────────────────
  157|         max_count = max(cluster_counts.values()) if cluster_counts else 0
  158|         concentration = max_count / n
  159|         if concentration > self._conc_thresh:
  160|             alerts.append(f"cluster_concentration={concentration:.3f}")
  161| 
  162|         # ── 3. Staleness ───────────────────────────────────────────────────────
  163|         stale_count   = sum(1 for r in records if r.age_days > self._max_staleness)
  164|         staleness_ratio = stale_count / n
  165|         if staleness_ratio > self._stale_thresh:
  166|             alerts.append(f"high_staleness={staleness_ratio:.3f}")
  167| 
  168|         # ── 4. Mean RR drift ───────────────────────────────────────────────────
  169|         rr_vals  = [r.rr_achieved for r in records]
  170|         mean_rr  = sum(rr_vals) / n
  171|         mean_rr_drift = abs(mean_rr)
  172|         if mean_rr > 1.8 or mean_rr < -1.5:
  173|             alerts.append(f"extreme_mean_rr={mean_rr:.3f}")
  174| 
  175|         # ── 5. Outcome contamination ───────────────────────────────────────────
  176|         sl_hits    = sum(1 for r in records if r.outcome == "SL_HIT")
  177|         sl_ratio   = sl_hits / n
  178|         if sl_ratio > self._contam_thresh:
  179|             alerts.append(f"outcome_contamination_sl={sl_ratio:.3f}")
  180|         # Severity score: 0 below 70% SL rate, 1.0 at 100%
  181|         contamination_score = max(0.0, (sl_ratio - 0.70) / 0.30)
  182| 
  183|         # ── 6. Anti-collapse: outcome entropy floor ────────────────────────────
  184|         # Shannon entropy over SL_HIT / TP_HIT / TIMEOUT.
  185|         # Low entropy → one outcome dominates → system may be training itself
  186|         # to fear a single failure mode → exploration collapse.
  187|         outcome_counts: dict[str, int] = {"SL_HIT": 0, "TP_HIT": 0, "TIMEOUT": 0}
  188|         for rec in records:
  189|             key = rec.outcome if rec.outcome in outcome_counts else "TIMEOUT"
  190|             outcome_counts[key] += 1
  191| 
  192|         outcome_entropy_raw = 0.0
  193|         for count in outcome_counts.values():
  194|             p = count / n
  195|             if p > 0:
  196|                 outcome_entropy_raw -= p * math.log2(p + 1e-12)
  197|         max_outcome_entropy = math.log2(3)   # 3 possible outcomes
  198|         norm_outcome_entropy = (
  199|             outcome_entropy_raw / max_outcome_entropy
  200|             if max_outcome_entropy > 0 else 0.0
  201|         )
  202| 
  203|         exploration_deficit = False
  204|         if norm_outcome_entropy < _OUTCOME_ENTROPY_FLOOR:
  205|             alerts.append(f"outcome_entropy_collapse={norm_outcome_entropy:.3f}")
  206|             exploration_deficit = True
  207| 
  208|         # ── 7. Novelty score: mid-range RR representation ─────────────────────
  209|         # Low fraction of intermediate outcomes → system biased toward extremes.
  210|         mid_range    = sum(1 for r in records if 0.2 <= r.rr_achieved <= 1.8)
  211|         novelty_score = mid_range / n
  212|         if novelty_score < _NOVELTY_SCORE_FLOOR:
  213|             alerts.append(f"low_novelty_score={novelty_score:.3f}")
  214| 
  215|         clean = len(alerts) == 0
  216| 
  217|         if not clean:
  218|             logger.warning(
  219|                 "ReplayDrift: %d alert(s) — %s", len(alerts), alerts
  220|             )
  221|         else:
  222|             logger.info(
  223|                 "ReplayDrift: clean audit (%d records, %d clusters)",
  224|                 n, k,
  225|             )
  226| 
  227|         report = DriftReport(
  228|             clean               = clean,
  229|             alerts              = alerts,
  230|             cluster_entropy     = round(norm_cluster_entropy, 4),
  231|             mean_rr_drift       = round(mean_rr_drift, 4),
  232|             staleness_ratio     = round(staleness_ratio, 4),
  233|             concentration_ratio = round(concentration, 4),
  234|             contamination_score = round(contamination_score, 4),
  235|             outcome_entropy     = round(norm_outcome_entropy, 4),
  236|             exploration_deficit = exploration_deficit,
  237|             novelty_score       = round(novelty_score, 4),
  238|         )
  239| 
  240|         self._write_audit_event(report, n_records=n, n_clusters=k)
  241|         return report

### replay.replay_drift_governor:ReplayDriftGovernor._write_audit_event  (src/replay/replay_drift_governor.py:243-293)
  243|     def _write_audit_event(
  244|         self,
  245|         report: DriftReport,
  246|         n_records: int,
  247|         n_clusters: int,
  248|     ) -> None:
  249|         """Write DRIFT_AUDIT event to logs/drift_audit.jsonl (fail-open)."""
  250|         try:
  251|             try:
  252|                 from events.event_fabric import make_event_envelope  # noqa: PLC0415
  253|                 record = make_event_envelope(
  254|                     event_type="DRIFT_AUDIT",
  255|                     instrument="",
  256|                     source="ReplayDriftGovernor",
  257|                     payload={
  258|                         "clean":               report.clean,
  259|                         "alerts":              report.alerts,
  260|                         "n_records":           n_records,
  261|                         "n_clusters":          n_clusters,
  262|                         "cluster_entropy":     report.cluster_entropy,
  263|                         "mean_rr_drift":       report.mean_rr_drift,
  264|                         "staleness_ratio":     report.staleness_ratio,
  265|                         "concentration_ratio": report.concentration_ratio,
  266|                         "contamination_score": report.contamination_score,
  267|                         "outcome_entropy":     report.outcome_entropy,
  268|                         "exploration_deficit": report.exploration_deficit,
  269|                         "novelty_score":       report.novelty_score,
  270|                     },
  271|                 )
  272|             except Exception:
  273|                 # Fallback: plain record without generation counter
  274|                 record = {
  275|                     "event_type": "DRIFT_AUDIT",
  276|                     "source":     "ReplayDriftGovernor",
  277|                     "timestamp":  time.strftime("%Y-%m-%dT%H:%M:%SZ"),
  278|                     "payload": {
  279|                         "clean":   report.clean,
  280|                         "alerts":  report.alerts,
  281|                         "n_records": n_records,
  282|                     },
  283|                 }
  284| 
  285|             _DRIFT_AUDIT_LOG.parent.mkdir(parents=True, exist_ok=True)
  286|             with _DRIFT_AUDIT_LOG.open("a", encoding="utf-8") as fh:
  287|                 fh.write(json.dumps(record) + "\n")
  288| 
  289|         except Exception as exc:
  290|             logger.debug(
  291|                 "ReplayDriftGovernor: drift_audit.jsonl write failed "
  292|                 "(non-blocking): %s", exc,
  293|             )
STUBS (callees outside this flow - signature + first docstring line only)
- events.event_fabric:make_event_envelope  src/events/event_fabric.py:119  `def make_event_envelope(`  - Create a canonical event envelope.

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


============================== PACKET C-0148 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0148 (tier C) - root replay.replay_similarity_index:ReplaySimilarityIndex.__init__
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): ReplaySimilarityIndex.__init__ -> ReplaySimilarityIndex.add_record [i] -> ReplaySimilarityIndex.set_precision_matrix [i] -> ReplaySimilarityIndex.aggregate_top_k_stats [i] -> ReplaySimilarityIndex.__len__ [i] -> ReplaySimilarityIndex.__repr__ [i]
- Called from: scripts.research.trace_knn:build

CODE (only these functions are under review; STUBS are context only)
### replay.replay_similarity_index:ReplaySimilarityIndex.__init__  (src/replay/replay_similarity_index.py:63-79)
   63|     def __init__(
   64|         self,
   65|         n_features: int,
   66|         decay_lambda: float = 0.023,
   67|         top_k: int = 10,
   68|         use_faiss: bool = True,
   69|     ):
   70|         self._n = n_features
   71|         self._decay_lambda = decay_lambda
   72|         self._top_k = top_k
   73|         self._use_faiss = use_faiss and _FAISS_AVAILABLE
   74| 
   75|         self._vectors: List[list] = []
   76|         self._metadata: List[dict] = []    # outcome, rr, cluster_id, age_days
   77|         self._precision_matrix: Optional[list] = None   # for Mahalanobis
   78|         self._index = None     # FAISS index (optional)
   79|         self._built = False

### replay.replay_similarity_index:ReplaySimilarityIndex.add_record  (src/replay/replay_similarity_index.py:83-95)
   83|     def add_record(self, vector: list, metadata: dict) -> None:
   84|         """
   85|         Add one feature vector + metadata dict.
   86| 
   87|         Metadata expected keys: outcome, rr, cluster_id, age_days.
   88|         Vector will be truncated/padded to n_features for schema migration safety.
   89|         """
   90|         if len(vector) != self._n:
   91|             # Silently truncate/pad for schema migration
   92|             vector = (list(vector) + [0.0] * self._n)[: self._n]
   93|         self._vectors.append(list(vector))
   94|         self._metadata.append(dict(metadata))
   95|         self._built = False

### replay.replay_similarity_index:ReplaySimilarityIndex.set_precision_matrix  (src/replay/replay_similarity_index.py:97-103)
   97|     def set_precision_matrix(self, P: list) -> None:
   98|         """
   99|         Set precision matrix (inverse covariance) for Mahalanobis similarity.
  100| 
  101|         P must be an n_features × n_features nested list of floats.
  102|         """
  103|         self._precision_matrix = P

### replay.replay_similarity_index:ReplaySimilarityIndex.aggregate_top_k_stats  (src/replay/replay_similarity_index.py:181-216)
  181|     def aggregate_top_k_stats(self, results: List[Tuple[float, dict]]) -> dict:
  182|         """
  183|         Aggregate win_rate and mean_rr from top-k search results.
  184| 
  185|         Weights are the decay-adjusted similarity scores returned by search().
  186| 
  187|         Returns
  188|         -------
  189|         dict with keys: win_rate, mean_rr, n_matched, confidence
  190|         """
  191|         if not results:
  192|             return {
  193|                 "win_rate":  0.5,
  194|                 "mean_rr":   0.0,
  195|                 "n_matched": 0,
  196|                 "confidence": 0.0,
  197|             }
  198| 
  199|         total_weight = sum(s for s, _ in results)
  200|         if total_weight <= 0:
  201|             return {
  202|                 "win_rate":   0.5,
  203|                 "mean_rr":    0.0,
  204|                 "n_matched":  len(results),
  205|                 "confidence": 0.0,
  206|             }
  207| 
  208|         w_wins = sum(s for s, m in results if float(m.get("rr", 0.0)) >= 1.0)
  209|         w_rr   = sum(s * float(m.get("rr", 0.0)) for s, m in results)
  210| 
  211|         return {
  212|             "win_rate":   round(w_wins / total_weight, 4),
  213|             "mean_rr":    round(w_rr   / total_weight, 4),
  214|             "n_matched":  len(results),
  215|             "confidence": round(min(1.0, total_weight / max(self._top_k, 1)), 4),
  216|         }

### replay.replay_similarity_index:ReplaySimilarityIndex.__repr__  (src/replay/replay_similarity_index.py:293-299)
  293|     def __repr__(self) -> str:
  294|         backend = "faiss" if (self._use_faiss and self._index is not None) else "linear"
  295|         return (
  296|             f"ReplaySimilarityIndex(n_features={self._n}, "
  297|             f"n_records={len(self._vectors)}, backend={backend}, "
  298|             f"built={self._built})"
  299|         )
TRIVIAL (omitted, <= 4 lines): ReplaySimilarityIndex.__len__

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


============================== PACKET C-0149 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0149 (tier C) - root replay.replay_similarity_index:ReplaySimilarityIndex.search
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): ReplaySimilarityIndex.search -> ReplaySimilarityIndex.build_index -> ReplaySimilarityIndex._faiss_search -> ReplaySimilarityIndex._linear_search -> ReplaySimilarityIndex._mahalanobis_sim -> _cosine_similarity
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### replay.replay_similarity_index:ReplaySimilarityIndex.search  (src/replay/replay_similarity_index.py:140-179)
  140|     def search(
  141|         self,
  142|         query: list,
  143|         method: str = "cosine",
  144|         cluster_filter: Optional[int] = None,
  145|     ) -> List[Tuple[float, dict]]:
  146|         """
  147|         Find top-k nearest neighbours with temporal decay weighting.
  148| 
  149|         Parameters
  150|         ----------
  151|         query          : query feature vector (truncated/padded to n_features)
  152|         method         : "cosine" | "mahalanobis"
  153|         cluster_filter : if set, restrict to records with this cluster_id
  154| 
  155|         Returns
  156|         -------
  157|         list of (weighted_score, metadata_dict) sorted descending by score.
  158|         Empty list when no records exist.
  159|         """
  160|         if not self._built:
  161|             self.build_index()
  162|         if not self._vectors:
  163|             return []
  164| 
  165|         # Normalise query length
  166|         query = (list(query) + [0.0] * self._n)[: self._n]
  167| 
  168|         # FAISS fast-path: cosine only, no cluster filter
  169|         if (
  170|             method == "cosine"
  171|             and self._use_faiss
  172|             and self._index is not None
  173|             and cluster_filter is None
  174|             and _NUMPY_AVAILABLE
  175|         ):
  176|             return self._faiss_search(query)
  177| 
  178|         # Linear scan (NumPy or pure-Python)
  179|         return self._linear_search(query, method, cluster_filter)

### replay.replay_similarity_index:ReplaySimilarityIndex.build_index  (src/replay/replay_similarity_index.py:105-138)
  105|     def build_index(self) -> None:
  106|         """
  107|         Build search index (FAISS inner-product or in-memory NumPy matrix).
  108| 
  109|         Safe to call multiple times — rebuilds when _built is False.
  110|         No-op when no records have been added.
  111|         """
  112|         if not self._vectors:
  113|             self._built = True
  114|             return
  115| 
  116|         if self._use_faiss and _FAISS_AVAILABLE and _NUMPY_AVAILABLE:
  117|             try:
  118|                 import numpy as np  # noqa: PLC0415
  119|                 mat = np.array(self._vectors, dtype=np.float32)
  120|                 # L2-normalise for inner-product cosine
  121|                 norms = np.linalg.norm(mat, axis=1, keepdims=True)
  122|                 norms = np.where(norms == 0, 1.0, norms)
  123|                 mat = mat / norms
  124|                 idx = _faiss.IndexFlatIP(self._n)
  125|                 idx.add(mat)
  126|                 self._index = idx
  127|                 logger.info(
  128|                     "ReplaySimilarityIndex: FAISS index built (%d vectors, dim=%d)",
  129|                     len(self._vectors), self._n,
  130|                 )
  131|             except Exception as exc:
  132|                 logger.warning(
  133|                     "ReplaySimilarityIndex: FAISS build failed (%s) — "
  134|                     "falling back to linear scan.", exc,
  135|                 )
  136|                 self._index = None
  137| 
  138|         self._built = True

### replay.replay_similarity_index:ReplaySimilarityIndex._faiss_search  (src/replay/replay_similarity_index.py:220-241)
  220|     def _faiss_search(self, query: list) -> List[Tuple[float, dict]]:
  221|         """FAISS inner-product cosine search with temporal decay."""
  222|         import numpy as np  # noqa: PLC0415
  223| 
  224|         q = np.array(query, dtype=np.float32).reshape(1, -1)
  225|         norm = float(np.linalg.norm(q)) or 1.0
  226|         q = q / norm
  227| 
  228|         k = min(self._top_k, len(self._vectors))
  229|         scores, indices = self._index.search(q, k)
  230| 
  231|         results: List[Tuple[float, dict]] = []
  232|         for score, idx in zip(scores[0], indices[0]):
  233|             if idx < 0:
  234|                 continue
  235|             meta = self._metadata[idx]
  236|             age = float(meta.get("age_days", 0.0))
  237|             decay = math.exp(-self._decay_lambda * age)
  238|             results.append((float(score) * decay, meta))
  239| 
  240|         results.sort(key=lambda x: x[0], reverse=True)
  241|         return results

### replay.replay_similarity_index:ReplaySimilarityIndex._linear_search  (src/replay/replay_similarity_index.py:243-266)
  243|     def _linear_search(
  244|         self,
  245|         query: list,
  246|         method: str,
  247|         cluster_filter: Optional[int],
  248|     ) -> List[Tuple[float, dict]]:
  249|         """Linear-scan search with optional cluster filter and temporal decay."""
  250|         candidates: List[Tuple[float, dict]] = []
  251| 
  252|         for vec, meta in zip(self._vectors, self._metadata):
  253|             if cluster_filter is not None and meta.get("cluster_id") != cluster_filter:
  254|                 continue
  255| 
  256|             if method == "mahalanobis" and self._precision_matrix is not None:
  257|                 sim = self._mahalanobis_sim(query, vec)
  258|             else:
  259|                 sim = _cosine_similarity(query, vec)
  260| 
  261|             age = float(meta.get("age_days", 0.0))
  262|             decay = math.exp(-self._decay_lambda * age)
  263|             candidates.append((sim * decay, meta))
  264| 
  265|         candidates.sort(key=lambda x: x[0], reverse=True)
  266|         return candidates[: self._top_k]

### replay.replay_similarity_index:ReplaySimilarityIndex._mahalanobis_sim  (src/replay/replay_similarity_index.py:268-286)
  268|     def _mahalanobis_sim(self, a: list, b: list) -> float:
  269|         """
  270|         Mahalanobis-based similarity via stored precision matrix.
  271| 
  272|         sim = exp(-0.5 × (a-b)ᵀ P (a-b))
  273| 
  274|         Clipped to prevent overflow: d² ≤ 500 → exp(-250) ≈ 0.
  275|         """
  276|         P = self._precision_matrix
  277|         n = min(len(a), len(b), len(P))
  278|         delta = [a[i] - b[i] for i in range(n)]
  279| 
  280|         d_sq = 0.0
  281|         for i in range(n):
  282|             row_dot = sum(float(P[i][j]) * delta[j] for j in range(n))
  283|             d_sq += delta[i] * row_dot
  284| 
  285|         d_sq = min(max(d_sq, 0.0), 500.0)
  286|         return math.exp(-0.5 * d_sq)

### replay.replay_similarity_index:_cosine_similarity  (src/replay/replay_similarity_index.py:35-41)
   35| def _cosine_similarity(a: list, b: list) -> float:
   36|     """Pure-Python cosine similarity — no NumPy dependency."""
   37|     n = min(len(a), len(b))
   38|     dot = sum(a[i] * b[i] for i in range(n))
   39|     norm_a = math.sqrt(sum(x * x for x in a[:n])) or 1e-12
   40|     norm_b = math.sqrt(sum(x * x for x in b[:n])) or 1e-12
   41|     return max(0.0, min(1.0, dot / (norm_a * norm_b)))

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.search[4]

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


============================== PACKET C-0150 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: C-0150 (tier C) - root replay.timing_advisor:cluster_key_from_features
- Intended behaviour (spec):
  SPEC: UNKNOWN (no authority card for these modules; classify mismatches as DOCUMENTATION GAP)
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): cluster_key_from_features -> cluster_key -> geometry_bucket -> TimingAdvisor.__init__ [i] -> TimingAdvisor.from_path [i] -> TimingAdvisor.loaded [i] -> TimingAdvisor.rank_score [i] -> TimingAdvisor.abnormality [i]
- Called from: scripts.analysis.build_pattern_library:build

CODE (only these functions are under review; STUBS are context only)
### replay.timing_advisor:cluster_key_from_features  (src/replay/timing_advisor.py:50-58)
   50| def cluster_key_from_features(direction: str, features: dict) -> str:
   51|     return cluster_key(
   52|         direction,
   53|         int(float(require(features, "session", section_name="features",
   54|                           consumer="cluster_key_from_features"))),
   55|         int(float(require(features, "volatility_regime", section_name="features",
   56|                           consumer="cluster_key_from_features"))),
   57|         geometry_bucket(features),
   58|     )

### replay.timing_advisor:geometry_bucket  (src/replay/timing_advisor.py:36-43)
   36| def geometry_bucket(features: dict) -> str:
   37|     br = float(require(features, "body_ratio", section_name="features",
   38|                        consumer="geometry_bucket"))
   39|     if br < _BODY_LO:
   40|         return "body_lo"
   41|     if br < _BODY_HI:
   42|         return "body_mid"
   43|     return "body_hi"

### replay.timing_advisor:TimingAdvisor.__init__  (src/replay/timing_advisor.py:64-71)
   64|     def __init__(self, library: Optional[dict]):
   65|         self._lib = library or {}
   66|         self._cells: Dict[str, dict] = self._lib.get("cells", {}) or {}
   67|         # Precompute expectancy_per_candle range for rank normalization.
   68|         epcs = [c["expectancy_per_candle"] for c in self._cells.values()
   69|                 if c.get("expectancy_per_candle") is not None]
   70|         self._epc_min = min(epcs) if epcs else 0.0
   71|         self._epc_max = max(epcs) if epcs else 0.0

### replay.timing_advisor:TimingAdvisor.from_path  (src/replay/timing_advisor.py:74-81)
   74|     def from_path(cls, path: "str | Path") -> "TimingAdvisor":
   75|         """Load a library JSON; fail-open to an empty (neutral) advisor."""
   76|         try:
   77|             data = json.loads(Path(path).read_text(encoding="utf-8"))
   78|         except (OSError, json.JSONDecodeError) as exc:
   79|             logger.warning("TimingAdvisor: cannot load %s (%s); neutral mode", path, exc)
   80|             data = {}
   81|         return cls(data)

### replay.timing_advisor:TimingAdvisor.rank_score  (src/replay/timing_advisor.py:88-95)
   88|     def rank_score(self, key: str) -> float:
   89|         cell = self._cells.get(key)
   90|         if not cell or cell.get("expectancy_per_candle") is None:
   91|             return 0.0
   92|         span = self._epc_max - self._epc_min
   93|         if span <= 0:
   94|             return 0.0
   95|         return round((cell["expectancy_per_candle"] - self._epc_min) / span, 4)

### replay.timing_advisor:TimingAdvisor.abnormality  (src/replay/timing_advisor.py:98-136)
   98|     def abnormality(self, key: str, candles_since_entry: int,
   99|                     reached_025R: bool,
  100|                     *, win_rate_floor: float = 0.5) -> dict:
  101|         """Advisory (non-binding) read of the cluster's win-rate-decay curve.
  102| 
  103|         Returns the empirical conditional win-rate for a live trade that has
  104|         gone `candles_since_entry` bars without (or with) reaching +0.25R.
  105|         `enabled` is always False in Phase 1 — advisory-only, weight 0.0.
  106|         """
  107|         neutral = {
  108|             "advisory": "NEUTRAL", "flag_abnormal": False,
  109|             "conditional_win_rate": None, "weight": 0.0,
  110|             "enabled": False, "reason": "no_cluster",
  111|         }
  112|         cell = self._cells.get(key)
  113|         if not cell:
  114|             return neutral
  115|         decay = cell.get("winrate_decay_on_025R", {})
  116|         if reached_025R:
  117|             return {**neutral, "reason": "reached_025R",
  118|                     "conditional_win_rate": cell.get("win_rate")}
  119|         # Pick the largest checkpoint <= candles_since_entry.
  120|         ks = sorted(int(k) for k in decay)
  121|         chosen = None
  122|         for k in ks:
  123|             if k <= candles_since_entry:
  124|                 chosen = k
  125|         if chosen is None:
  126|             return {**neutral, "reason": "too_early"}
  127|         cwr = decay[str(chosen)].get("win_rate_if_not_by_k")
  128|         return {
  129|             "advisory": "ABNORMAL" if (cwr is not None and cwr < win_rate_floor) else "NORMAL",
  130|             "flag_abnormal": bool(cwr is not None and cwr < win_rate_floor),
  131|             "conditional_win_rate": cwr,
  132|             "checkpoint_candle": chosen,
  133|             "weight": 0.0,           # DORMANT — advisory only in Phase 1
  134|             "enabled": False,
  135|             "reason": "decay_curve",
  136|         }
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.strict_config:require  src/config_layer/strict_config.py:90  `def require(`  - Return ``section[key]``; raise ``ConfigKeyMissingError`` if the key is absent.
TRIVIAL (omitted, <= 4 lines): cluster_key, TimingAdvisor.loaded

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

