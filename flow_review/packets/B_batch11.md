
============================== PACKET B-0186 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0186 (tier B) - root research.episodes.projectors.detection:project_stream
- Intended behaviour (spec):
  [research.episodes.schema] (authority: src/research/episodes/schema.py module docstring (protocol OE_L1))
  - Canonical episode = ENTRY SNAPSHOT + OBSERVATION TIMELINE + PROVENANCE only; labels/events/annotations are derived artifacts with their own provenance.
  - EpisodeProvenance has NO exit_policy_hash (policy identity lives on the LabelSet); Derived has NO stop/tp (policy state). Derived is a recomputable cache (EpisodeStep.derived may be None in storage and is rebuilt via recompute_derived()).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): freeze_block -> builder_hash [i] -> entry_geometry_hash [i] -> episode_id [i]
- Called from: research.episodes.builder:build_episode, research.episodes.protocol:compute_protocol_hash
KNOWN (already recorded - do NOT re-report these):
- F-076: 9 SMC primitives (order block, FVG, breaker, mitigation, PDH/PDL, EQH/EQL, CHoCH) are now canonical features — schema 39→48 (v4.0→v5.0), all

CODE (only these functions are under review; STUBS are context only)
### research.episodes.protocol:freeze_block  (src/research/episodes/protocol.py:116-162)
  116| def freeze_block() -> dict[str, Any]:
  117|     """Machine-readable freeze payload (hashed into the protocol hash)."""
  118|     return {
  119|         "protocol_id": PROTOCOL_ID,
  120|         "supersedes": PROTOCOL_ID_SUPERSEDED,
  121|         "root_type": ROOT_TYPE,
  122|         "populations": list(POPULATIONS),
  123|         "t_convention": {
  124|             "t_zero_is_entry_bar": T_ZERO_IS_ENTRY_BAR,
  125|             "policy_walk_starts_at_t": POLICY_WALK_STARTS_AT_T,
  126|         },
  127|         "observation_schema_version": OBSERVATION_SCHEMA_VERSION,
  128|         "observation_fields": list(OBSERVATION_FIELDS),
  129|         "feature_namespaces": {
  130|             "namespaces": list(FEATURE_NAMESPACES),
  131|             "canonical_is_frozen": CANONICAL_NAMESPACE_IS_FROZEN,
  132|             "candidate_authority": CANDIDATE_NAMESPACE_AUTHORITY,
  133|             "candidate_excluded_from_content_hash": True,
  134|             "graduation": "candidate -> canonical only via ΔG001 + FEATURE_IDENTITY_CHANGE",
  135|         },
  136|         "v1_policies": list(V1_POLICIES),
  137|         "governing_policy": GOVERNING_POLICY,
  138|         "policy_kernel": POLICY_KERNEL,
  139|         "max_forward": MAX_FORWARD,
  140|         "cost_bps": COST_BPS,
  141|         "pit_status": PIT_STATUS,
  142|         "timeframe": TIMEFRAME,
  143|         "artifact_root": ARTIFACT_ROOT,
  144|         "forbidden_as_canonical": list(FORBIDDEN_AS_CANONICAL),
  145|         "invariants": {
  146|             "episode_is_policy_independent": True,
  147|             "exit_policy_hash_lives_on_labelset_not_episode": True,
  148|             "events_are_derived_never_stored_in_episode": True,
  149|             "observations_immutable_annotations_versioned": True,
  150|             "no_second_exit_kernel": True,
  151|             "production_behavior_changed": "NO",
  152|         },
  153|         "non_goals": [
  154|             "live / hot-path episode construction",
  155|             "TradeJournal writing the research store",
  156|             "nested episodes inside opportunities.jsonl as system of record",
  157|             "multi-level (partial TP / TP1+TP2) exit policies",
  158|             "training tensors as canonical storage",
  159|             "promotion / fusion / spine-wiring authority",
  160|         ],
  161|         "authority": AUTHORITY,
  162|     }

### research.episodes.builder:builder_hash  (src/research/episodes/builder.py:40-45)
   40| def builder_hash() -> str:
   41|     """SHA-256 of this module's source — pins which code produced an episode."""
   42|     import research.episodes.builder as _self
   43| 
   44|     src = inspect.getsource(_self)
   45|     return hashlib.sha256(src.encode("utf-8")).hexdigest()[:32]

### research.episodes.schema:entry_geometry_hash  (src/research/episodes/schema.py:238-246)
  238| def entry_geometry_hash(entry: EntrySnapshot) -> str:
  239|     payload = {
  240|         "direction": entry.direction,
  241|         "entry_price": round(entry.entry_price, 8),
  242|         "sl_price": round(entry.sl_price, 8),
  243|         "tp_price": None if entry.tp_price is None else round(entry.tp_price, 8),
  244|     }
  245|     blob = json.dumps(payload, sort_keys=True, separators=(",", ":"))
  246|     return hashlib.sha256(blob.encode("utf-8")).hexdigest()[:32]

### research.episodes.schema:episode_id  (src/research/episodes/schema.py:226-235)
  226| def episode_id(instrument: str, timestamp: str, direction: str,
  227|                entry: float, sl: float, population: str) -> str:
  228|     """Deterministic identity.
  229| 
  230|     Same shape as `clean_labels.builder._unit_id` (instrument|ts|direction|entry|sl)
  231|     plus `population`, so a detection episode and a spine episode at the same bar
  232|     are distinct records rather than colliding.
  233|     """
  234|     raw = f"{instrument}|{timestamp}|{direction}|{entry:.8f}|{sl:.8f}|{population}"
  235|     return hashlib.sha1(raw.encode("utf-8")).hexdigest()[:16]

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


============================== PACKET B-0187 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0187 (tier B) - root research.episodes.query:QueryResult.n
- Intended behaviour (spec):
  [research.episodes.query] (authority: src/research/episodes/query.py module docstring)
  - Library API (no string DSL). Results are VIEWS, never new truth; chaining is immutable (every builder method returns a NEW query); query_hash() is a stable digest of the ordered predicate list.
  - Selection on a DERIVED path (where_derived) uses information after entry and is forward-looking: it is NOT an edge.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): QueryResult.n -> QueryResult.episode_ids [i] -> QueryResult.label_values [i] -> QueryResult.summary [i] -> reached_r_within [i] -> max_adverse_r_at_least [i] -> min_forward_bars [i] -> EpisodeQuery.filter_population [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### research.episodes.query:QueryResult.summary  (src/research/episodes/query.py:89-98)
   89|     def summary(self) -> dict[str, Any]:
   90|         return {
   91|             "query_hash": self.query_hash,
   92|             "steps": list(self.steps),
   93|             "n_input": self.n_input,
   94|             "n_selected": self.n,
   95|             "funnel": [{"step": s, "surviving": k} for s, k in self.funnel],
   96|             "joined_labels": len(self.labels),
   97|             "joined_events": len(self.events),
   98|         }

### research.episodes.query:reached_r_within  (src/research/episodes/query.py:104-114)
  104| def reached_r_within(r: float, bars: int) -> DerivedPredicate:
  105|     """MFE reaches `r` R at or before step `bars`."""
  106|     def _p(ep, derived):
  107|         for step, d in zip(ep.steps, derived):
  108|             if d is None or step.obs.t > bars:
  109|                 continue
  110|             if d.mfe_raw >= r * ep.entry.risk_distance:   # kernel arithmetic, raw units
  111|                 return True
  112|         return False
  113|     _p.__name__ = f"reached_r_within(r={r},bars={bars})"
  114|     return _p

### research.episodes.query:max_adverse_r_at_least  (src/research/episodes/query.py:117-131)
  117| def max_adverse_r_at_least(floor_r: float, within: int | None = None) -> DerivedPredicate:
  118|     """Adverse excursion never drops below `floor_r` (a negative number).
  119| 
  120|     e.g. `max_adverse_r_at_least(-0.4)` keeps episodes that never went worse than −0.4R.
  121|     """
  122|     def _p(ep, derived):
  123|         risk = ep.entry.risk_distance
  124|         for step, d in zip(ep.steps, derived):
  125|             if d is None or (within is not None and step.obs.t > within):
  126|                 continue
  127|             if d.mae_raw < floor_r * risk:
  128|                 return False
  129|         return True
  130|     _p.__name__ = f"max_adverse_r_at_least(floor_r={floor_r},within={within})"
  131|     return _p

### research.episodes.query:min_forward_bars  (src/research/episodes/query.py:134-139)
  134| def min_forward_bars(n: int) -> DerivedPredicate:
  135|     """Episode carries at least `n` forward observations (power guard)."""
  136|     def _p(ep, derived):
  137|         return len(ep.forward_steps) >= n
  138|     _p.__name__ = f"min_forward_bars(n={n})"
  139|     return _p
STUBS (callees outside this flow - signature + first docstring line only)
- research.episodes.query:EpisodeQuery._next  src/research/episodes/query.py:156  `def _next(self, desc: str, op: Callable[..., Any] | None = None,`
TRIVIAL (omitted, <= 4 lines): QueryResult.n, QueryResult.episode_ids, QueryResult.label_values, EpisodeQuery.filter_population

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


============================== PACKET B-0188 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0188 (tier B) - root research.episodes.query:EpisodeQuery.filter_instrument
- Intended behaviour (spec):
  [research.episodes.query] (authority: src/research/episodes/query.py module docstring)
  - Library API (no string DSL). Results are VIEWS, never new truth; chaining is immutable (every builder method returns a NEW query); query_hash() is a stable digest of the ordered predicate list.
  - Selection on a DERIVED path (where_derived) uses information after entry and is forward-looking: it is NOT an edge.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): EpisodeQuery.filter_instrument -> EpisodeQuery.filter_direction [i] -> EpisodeQuery.filter_time_range [i] -> EpisodeQuery.filter [i] -> EpisodeQuery._next -> EpisodeQuery.__init__ -> EpisodeQuery.where_derived [i] -> EpisodeQuery.join_labels [i]
- Called from: research.episodes.query:EpisodeQuery.filter_population, research.episodes.query:EpisodeQuery.join_events, research.episodes.query:EpisodeQuery.limit, research.episodes.query:EpisodeQuery.where_events, research.episodes.query:EpisodeQuery.where_label

CODE (only these functions are under review; STUBS are context only)
### research.episodes.query:EpisodeQuery.filter_time_range  (src/research/episodes/query.py:180-194)
  180|     def filter_time_range(self, start: str | None = None,
  181|                           end: str | None = None) -> "EpisodeQuery":
  182|         """Half-open [start, end) on the entry timestamp.
  183| 
  184|         Timestamps are canonical 'YYYY-MM-DD HH:MM:SS' strings, so lexicographic
  185|         comparison is chronological — no parsing, no timezone guessing.
  186|         """
  187|         def _p(ep):
  188|             ts = ep.entry.timestamp
  189|             if start is not None and ts < start:
  190|                 return False
  191|             if end is not None and ts >= end:
  192|                 return False
  193|             return True
  194|         return self._next(f"filter_time_range({start},{end})", _p)

### research.episodes.query:EpisodeQuery._next  (src/research/episodes/query.py:156-165)
  156|     def _next(self, desc: str, op: Callable[..., Any] | None = None,
  157|               **attrs: Any) -> "EpisodeQuery":
  158|         q = EpisodeQuery(self._episodes)
  159|         q._ops = [*self._ops, (desc, op)]   # op is None for join markers
  160|         q._label_policy = self._label_policy
  161|         q._event_rulepack = self._event_rulepack
  162|         q._evaluator = self._evaluator
  163|         for k, v in attrs.items():
  164|             setattr(q, k, v)
  165|         return q

### research.episodes.query:EpisodeQuery.__init__  (src/research/episodes/query.py:148-153)
  148|     def __init__(self, episodes: Iterable[OpportunityEpisode]):
  149|         self._episodes: list[OpportunityEpisode] = list(episodes)
  150|         self._ops: list[tuple[str, Callable[..., Any]]] = []
  151|         self._label_policy: str | None = None
  152|         self._event_rulepack: str | None = None
  153|         self._evaluator: PolicyEvaluator | None = None

### research.episodes.query:EpisodeQuery.where_derived  (src/research/episodes/query.py:203-208)
  203|     def where_derived(self, predicate: DerivedPredicate,
  204|                       name: str | None = None) -> "EpisodeQuery":
  205|         """Predicate over the derived path. Rebuilds Derived for lean corpora."""
  206|         label = name or getattr(predicate, "__name__", "<predicate>")
  207|         return self._next(f"where_derived({label})",
  208|                           lambda ep: predicate(ep, resolved_derived(ep)))

### research.episodes.query:EpisodeQuery.join_labels  (src/research/episodes/query.py:211-216)
  211|     def join_labels(self, policy_id: str = GOVERNING_POLICY,
  212|                     evaluator: PolicyEvaluator | None = None) -> "EpisodeQuery":
  213|         q = self._next(f"join_labels({policy_id})")
  214|         q._label_policy = policy_id
  215|         q._evaluator = evaluator or self._evaluator
  216|         return q
STUBS (callees outside this flow - signature + first docstring line only)
- research.episodes.schema:resolved_derived  src/research/episodes/schema.py:249  `def resolved_derived(episode: "OpportunityEpisode") -> list[Derived | None]:`  - The episode's Derived layer, rebuilt if the corpus was stored observation-only.
TRIVIAL (omitted, <= 4 lines): EpisodeQuery.filter_instrument, EpisodeQuery.filter_direction, EpisodeQuery.filter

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


============================== PACKET B-0189 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0189 (tier B) - root research.episodes.query:EpisodeQuery.join_events
- Intended behaviour (spec):
  [research.episodes.query] (authority: src/research/episodes/query.py module docstring)
  - Library API (no string DSL). Results are VIEWS, never new truth; chaining is immutable (every builder method returns a NEW query); query_hash() is a stable digest of the ordered predicate list.
  - Selection on a DERIVED path (where_derived) uses information after entry and is forward-looking: it is NOT an edge.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): EpisodeQuery.join_events -> EpisodeQuery.where_label [i] -> EpisodeQuery.where_events [i] -> EpisodeQuery.limit [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### research.episodes.query:EpisodeQuery.where_label  (src/research/episodes/query.py:224-229)
  224|     def where_label(self, predicate: Callable[[LabelSet], bool],
  225|                     name: str | None = None) -> "EpisodeQuery":
  226|         if self._label_policy is None:
  227|             raise ValueError("where_label requires join_labels(...) first")
  228|         label = name or getattr(predicate, "__name__", "<predicate>")
  229|         return self._next(f"where_label({label})", ("label", predicate))

### research.episodes.query:EpisodeQuery.where_events  (src/research/episodes/query.py:231-236)
  231|     def where_events(self, predicate: Callable[[EventSet], bool],
  232|                      name: str | None = None) -> "EpisodeQuery":
  233|         if self._event_rulepack is None:
  234|             raise ValueError("where_events requires join_events(...) first")
  235|         label = name or getattr(predicate, "__name__", "<predicate>")
  236|         return self._next(f"where_events({label})", ("event", predicate))
STUBS (callees outside this flow - signature + first docstring line only)
- research.episodes.query:EpisodeQuery._next  src/research/episodes/query.py:156  `def _next(self, desc: str, op: Callable[..., Any] | None = None,`
TRIVIAL (omitted, <= 4 lines): EpisodeQuery.join_events, EpisodeQuery.limit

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


============================== PACKET B-0190 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0190 (tier B) - root research.episodes.query:EpisodeQuery.run
- Intended behaviour (spec):
  [research.episodes.policy] (authority: src/research/episodes/policy.py module docstring; substrate section 18)
  - PolicyEvaluator wraps research.measurement.forward_walk and contains NO exit logic of its own (no SL/TP comparison, tie-break or trailing ratchet); its labels must be field-identical to what clean_labels produces from the same units.
  - The Signal is reconstructed as in clean_labels.builder: atr = risk_distance, sl_atr_mult = 1.0, tp_atr_mult = |tp-entry|/risk. Multi-level exits (TP1/TP2 + partial, F-056) are a declared non-goal. The episode is never mutated.
  [research.episodes.query] (authority: src/research/episodes/query.py module docstring)
  - Library API (no string DSL). Results are VIEWS, never new truth; chaining is immutable (every builder method returns a NEW query); query_hash() is a stable digest of the ordered predicate list.
  - Selection on a DERIVED path (where_derived) uses information after entry and is forward-looking: it is NOT an edge.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): EpisodeQuery.run -> PolicyEvaluator.__init__ -> EpisodeQuery.query_hash -> EpisodeQuery.describe
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### research.episodes.query:EpisodeQuery.run  (src/research/episodes/query.py:255-297)
  255|     def run(self) -> QueryResult:
  256|         survivors = list(self._episodes)
  257|         funnel: list[tuple[str, int]] = [("input", len(survivors))]
  258|         labels: dict[str, LabelSet] = {}
  259|         events: dict[str, EventSet] = {}
  260| 
  261|         evaluator = self._evaluator or PolicyEvaluator()
  262|         engine = EventEngine()
  263| 
  264|         for desc, op in self._ops:
  265|             if op is None:                              # a join marker
  266|                 if desc.startswith("join_labels"):
  267|                     labels = {ep.episode_id: evaluator.evaluate(ep, self._label_policy)
  268|                               for ep in survivors}
  269|                 elif desc.startswith("join_events"):
  270|                     events = {ep.episode_id: engine.detect(ep, self._event_rulepack)
  271|                               for ep in survivors}
  272|             elif isinstance(op, tuple):
  273|                 kind, arg = op
  274|                 if kind == "limit":
  275|                     survivors = survivors[:arg]
  276|                 elif kind == "label":
  277|                     survivors = [ep for ep in survivors if arg(labels[ep.episode_id])]
  278|                 elif kind == "event":
  279|                     survivors = [ep for ep in survivors if arg(events[ep.episode_id])]
  280|             else:
  281|                 survivors = [ep for ep in survivors if op(ep)]
  282|             funnel.append((desc, len(survivors)))
  283| 
  284|         # Keep joined artifacts aligned with the FINAL selection.
  285|         kept = {ep.episode_id for ep in survivors}
  286|         labels = {k: v for k, v in labels.items() if k in kept}
  287|         events = {k: v for k, v in events.items() if k in kept}
  288| 
  289|         return QueryResult(
  290|             episodes=survivors,
  291|             query_hash=self.query_hash(),
  292|             steps=self.describe(),
  293|             n_input=len(self._episodes),
  294|             labels=labels,
  295|             events=events,
  296|             funnel=funnel,
  297|         )

### research.episodes.query:EpisodeQuery.query_hash  (src/research/episodes/query.py:242-249)
  242|     def query_hash(self) -> str:
  243|         """Stable digest of the ordered predicate list — the selection's paper trail.
  244| 
  245|         A bare `lambda` contributes '<lambda>', which weakens the trail; pass `name=`
  246|         or use the predicate factories (which name themselves) when it matters.
  247|         """
  248|         blob = json.dumps([d for d, _ in self._ops], separators=(",", ":"))
  249|         return hashlib.sha256(blob.encode("utf-8")).hexdigest()[:32]
TRIVIAL (omitted, <= 4 lines): PolicyEvaluator.__init__, EpisodeQuery.describe

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.detect[13], ?.evaluate[10], ?.sha256[2], research.episodes.events.EventEngine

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


============================== PACKET B-0191 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0191 (tier B) - root research.episodes.schema:EntrySnapshot.risk_distance
- Intended behaviour (spec):
  [research.episodes.schema] (authority: src/research/episodes/schema.py module docstring (protocol OE_L1))
  - Canonical episode = ENTRY SNAPSHOT + OBSERVATION TIMELINE + PROVENANCE only; labels/events/annotations are derived artifacts with their own provenance.
  - EpisodeProvenance has NO exit_policy_hash (policy identity lives on the LabelSet); Derived has NO stop/tp (policy state). Derived is a recomputable cache (EpisodeStep.derived may be None in storage and is rebuilt via recompute_derived()).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): EntrySnapshot.risk_distance -> EntrySnapshot.tp_reward_mult [i] -> OpportunityEpisode.__post_init__ [i] -> OpportunityEpisode.forward_steps [i] -> OpportunityEpisode.content_hash [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### research.episodes.schema:EntrySnapshot.tp_reward_mult  (src/research/episodes/schema.py:141-148)
  141|     def tp_reward_mult(self) -> float | None:
  142|         """|tp - entry| / risk — the `tp_atr_mult` a policy feeds the kernel."""
  143|         if self.tp_price is None:
  144|             return None
  145|         risk = self.risk_distance
  146|         if risk <= 0:
  147|             return None
  148|         return abs(self.tp_price - self.entry_price) / risk

### research.episodes.schema:OpportunityEpisode.__post_init__  (src/research/episodes/schema.py:185-190)
  185|     def __post_init__(self) -> None:
  186|         if self.population not in POPULATIONS:
  187|             raise ValueError(
  188|                 f"OpportunityEpisode: unknown population {self.population!r} "
  189|                 f"(expected one of {POPULATIONS})"
  190|             )

### research.episodes.schema:OpportunityEpisode.content_hash  (src/research/episodes/schema.py:197-220)
  197|     def content_hash(self) -> str:
  198|         """SHA-256 over identity + entry geometry + the OBSERVATION timeline.
  199| 
  200|         Deliberately excludes `derived` and `annotations`: they are regenerable
  201|         caches, so an episode whose cache was dropped or re-annotated is the SAME
  202|         canonical episode. Excludes provenance timestamps for the same reason.
  203| 
  204|         Also excludes `entry.candidate_features` — the candidate namespace is a
  205|         versioned interpretation that research is expected to change constantly, so
  206|         it must not re-identify the episode it annotates.
  207|         """
  208|         entry = {k: v for k, v in asdict(self.entry).items() if k != "candidate_features"}
  209|         payload = {
  210|             "episode_id": self.episode_id,
  211|             "population": self.population,
  212|             "instrument": self.instrument,
  213|             "timeframe": self.timeframe,
  214|             "entry": entry,
  215|             "observations": [asdict(s.obs) for s in self.steps],
  216|             "observation_schema_version": self.provenance.observation_schema_version,
  217|             "schema_version": self.provenance.schema_version,
  218|         }
  219|         blob = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str)
  220|         return hashlib.sha256(blob.encode("utf-8")).hexdigest()
TRIVIAL (omitted, <= 4 lines): EntrySnapshot.risk_distance, OpportunityEpisode.forward_steps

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

