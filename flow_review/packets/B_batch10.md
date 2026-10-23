
============================== PACKET B-0178 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0178 (tier B) - root research.episodes.events:EventSet.kinds
- Intended behaviour (spec):
  [research.episodes.events] (authority: src/research/episodes/events.py module docstring)
  - EventEngine derives sparse milestones from an episode timeline: PURE (same episode + rulepack -> same EventSet; no I/O/randomness/clock), POLICY-FREE (a detector may read the entry geometry and the observation prefix, never an exit policy; TP_TOUCH means price reached the level, not that the trade won), NON-MUTATING.
  - Detectors consume the Derived layer (mfe_r / mae_r / unrealized_pnl_r / distance_to_sl_raw), recomputed on the fly if the episode was stored observation-only.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): EventSet.kinds -> EventSet.first [i] -> EventSet.of_kind [i] -> EventSet.to_dict [i] -> _detect_entry [i] -> _detect_reached_r [i] -> _detect_new_mfe [i] -> _detect_new_mae [i]
- Called from: tools.h4_long_holdout.replica:parents

CODE (only these functions are under review; STUBS are context only)
### research.episodes.events:EventSet.first  (src/research/episodes/events.py:70-77)
   70|     def first(self, kind: str, **match: Any) -> EpisodeEvent | None:
   71|         """First event of `kind` whose payload matches every `match` item."""
   72|         for e in self.events:
   73|             if e.kind != kind:
   74|                 continue
   75|             if all(e.payload.get(k) == v for k, v in match.items()):
   76|                 return e
   77|         return None

### research.episodes.events:_detect_reached_r  (src/research/episodes/events.py:122-142)
  122| def _detect_reached_r(entry, steps, derived, params) -> list[tuple[str, int, dict]]:
  123|     """First bar at which running MFE crosses each R threshold.
  124| 
  125|     Comparison is in RAW PRICE UNITS (`mfe >= r * risk`), byte-for-byte the predicate
  126|     `horizon_excursion` uses for `bars_to_first_1r` (`fav >= risk`) — not a ratio
  127|     against a tolerance. Measured on the real BNBUSDT corpus: the ratio form with a
  128|     1e-12 epsilon disagreed on 2/2999 episodes, where a true excursion of
  129|     0.9999999999998966 R sat exactly on the 1R boundary. The kernel is the governing
  130|     definition, so this detector adopts its arithmetic rather than approximating it.
  131|     """
  132|     risk = entry.risk_distance
  133|     out = []
  134|     from config_layer.strict_config import require
  135|     for r in require(params, "r_thresholds", section_name="episodes.rulepack", consumer="_detect_reached_r"):
  136|         for step, d in zip(steps, derived):
  137|             if d is None:
  138|                 continue
  139|             if d.mfe_raw >= r * risk:
  140|                 out.append(("REACHED_R", step.obs.t, {"r": float(r)}))
  141|                 break
  142|     return out

### research.episodes.events:_detect_new_mfe  (src/research/episodes/events.py:145-154)
  145| def _detect_new_mfe(entry, steps, derived, params) -> list[tuple[str, int, dict]]:
  146|     """Every bar that sets a new favorable extreme."""
  147|     out, best = [], 0.0
  148|     for step, d in zip(steps, derived):
  149|         if d is None:
  150|             continue
  151|         if d.mfe_r > best + 1e-12:
  152|             best = d.mfe_r
  153|             out.append(("NEW_MFE", step.obs.t, {"mfe_r": round(d.mfe_r, 6)}))
  154|     return out

### research.episodes.events:_detect_new_mae  (src/research/episodes/events.py:157-166)
  157| def _detect_new_mae(entry, steps, derived, params) -> list[tuple[str, int, dict]]:
  158|     """Every bar that sets a new adverse extreme."""
  159|     out, worst = [], 0.0
  160|     for step, d in zip(steps, derived):
  161|         if d is None:
  162|             continue
  163|         if d.mae_r < worst - 1e-12:
  164|             worst = d.mae_r
  165|             out.append(("NEW_MAE", step.obs.t, {"mae_r": round(d.mae_r, 6)}))
  166|     return out
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.strict_config:require  src/config_layer/strict_config.py:90  `def require(`  - Return ``section[key]``; raise ``ConfigKeyMissingError`` if the key is absent.
TRIVIAL (omitted, <= 4 lines): EventSet.kinds, EventSet.of_kind, EventSet.to_dict, _detect_entry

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


============================== PACKET B-0179 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0179 (tier B) - root research.episodes.events:_detect_be_eligible
- Intended behaviour (spec):
  [research.episodes.events] (authority: src/research/episodes/events.py module docstring)
  - EventEngine derives sparse milestones from an episode timeline: PURE (same episode + rulepack -> same EventSet; no I/O/randomness/clock), POLICY-FREE (a detector may read the entry geometry and the observation prefix, never an exit policy; TP_TOUCH means price reached the level, not that the trade won), NON-MUTATING.
  - Detectors consume the Derived layer (mfe_r / mae_r / unrealized_pnl_r / distance_to_sl_raw), recomputed on the fly if the episode was stored observation-only.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _detect_be_eligible -> _detect_sl_threat [i] -> _detect_tp_touch [i] -> register_rulepack [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### research.episodes.events:_detect_be_eligible  (src/research/episodes/events.py:169-184)
  169| def _detect_be_eligible(entry, steps, derived, params) -> list[tuple[str, int, dict]]:
  170|     """First bar at which a break-even stop move would be justified.
  171| 
  172|     Threshold is rulepack-declared, NOT hardcoded: 'when is BE earned' is a research
  173|     question, and different packs should be able to disagree without a code change.
  174|     """
  175|     from config_layer.strict_config import require
  176|     thr = require(params, "be_mfe_r", section_name="episodes.rulepack", consumer="_detect_be_eligible")
  177|     risk = entry.risk_distance
  178|     for step, d in zip(steps, derived):
  179|         if d is None:
  180|             continue
  181|         if d.mfe_raw >= thr * risk:      # raw units, same as REACHED_R
  182|             return [("BE_ELIGIBLE", step.obs.t, {"mfe_r": round(d.mfe_r, 6),
  183|                                                  "threshold_r": float(thr)})]
  184|     return []

### research.episodes.events:_detect_sl_threat  (src/research/episodes/events.py:187-204)
  187| def _detect_sl_threat(entry, steps, derived, params) -> list[tuple[str, int, dict]]:
  188|     """Bars where the CLOSE sits within `threat_r` of the stop.
  189| 
  190|     Close-based on purpose: a wick that pierces the stop is an exit question, and
  191|     exits belong to the PolicyEvaluator. This measures pressure, not resolution.
  192|     """
  193|     from config_layer.strict_config import require
  194|     thr = require(params, "sl_threat_r", section_name="episodes.rulepack", consumer="_detect_sl_threat")
  195|     risk = entry.risk_distance
  196|     out = []
  197|     for step, d in zip(steps, derived):
  198|         if d is None or risk <= 0:
  199|             continue
  200|         dist_r = d.distance_to_sl_raw / risk
  201|         if d.distance_to_sl_raw <= thr * risk:
  202|             out.append(("SL_THREAT", step.obs.t, {"distance_to_sl_r": round(dist_r, 6),
  203|                                                   "threshold_r": float(thr)}))
  204|     return out

### research.episodes.events:_detect_tp_touch  (src/research/episodes/events.py:207-222)
  207| def _detect_tp_touch(entry, steps, derived, params) -> list[tuple[str, int, dict]]:
  208|     """First bar whose range reaches the target LEVEL.
  209| 
  210|     NOT `TP_HIT`: this is pure geometry. Whether the touch closes the position (and
  211|     whether SL got there first) is decided by an exit policy, never here.
  212|     """
  213|     if entry.tp_price is None:
  214|         return []
  215|     is_long = entry.direction == "long"
  216|     for step in steps:
  217|         if step.obs.t < 1:
  218|             continue
  219|         touched = (step.obs.high >= entry.tp_price) if is_long else (step.obs.low <= entry.tp_price)
  220|         if touched:
  221|             return [("TP_TOUCH", step.obs.t, {"tp_price": entry.tp_price})]
  222|     return []

### research.episodes.events:register_rulepack  (src/research/episodes/events.py:253-267)
  253| def register_rulepack(pack: Rulepack) -> None:
  254|     """Add a rulepack. Existing packs are immutable — re-registering an id raises.
  255| 
  256|     This is the whole regenerability story: a new pack yields a new EventSet over
  257|     the SAME untouched episodes.
  258|     """
  259|     if pack.rulepack_id in RULEPACKS:
  260|         raise ValueError(
  261|             f"rulepack {pack.rulepack_id!r} already registered — versions are immutable; "
  262|             "publish a new id instead of mutating one"
  263|         )
  264|     unknown = [d for d in pack.detectors if d not in DETECTORS]
  265|     if unknown:
  266|         raise ValueError(f"rulepack {pack.rulepack_id!r} names unknown detectors: {unknown}")
  267|     RULEPACKS[pack.rulepack_id] = pack
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.strict_config:require  src/config_layer/strict_config.py:90  `def require(`  - Return ``section[key]``; raise ``ConfigKeyMissingError`` if the key is absent.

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


============================== PACKET B-0180 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0180 (tier B) - root research.episodes.events:EventEngine.detect_many
- Intended behaviour (spec):
  [research.episodes.events] (authority: src/research/episodes/events.py module docstring)
  - EventEngine derives sparse milestones from an episode timeline: PURE (same episode + rulepack -> same EventSet; no I/O/randomness/clock), POLICY-FREE (a detector may read the entry geometry and the observation prefix, never an exit policy; TP_TOUCH means price reached the level, not that the trade won), NON-MUTATING.
  - Detectors consume the Derived layer (mfe_r / mae_r / unrealized_pnl_r / distance_to_sl_raw), recomputed on the fly if the episode was stored observation-only.
  [research.episodes.schema] (authority: src/research/episodes/schema.py module docstring (protocol OE_L1))
  - Canonical episode = ENTRY SNAPSHOT + OBSERVATION TIMELINE + PROVENANCE only; labels/events/annotations are derived artifacts with their own provenance.
  - EpisodeProvenance has NO exit_policy_hash (policy identity lives on the LabelSet); Derived has NO stop/tp (policy state). Derived is a recomputable cache (EpisodeStep.derived may be None in storage and is rebuilt via recompute_derived()).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): EventEngine.detect_many -> EventEngine.detect -> resolved_derived -> recompute_derived -> engine_hash -> Rulepack.hash [i]
- Called from: research.episodes.builder:build_episode, research.episodes.flat:flat_rows, research.episodes.projectors.spine:aggregate_path_parity, research.episodes.query:EpisodeQuery.where_derived, research.episodes.store:from_dict

CODE (only these functions are under review; STUBS are context only)
### research.episodes.events:EventEngine.detect  (src/research/episodes/events.py:276-308)
  276|     def detect(self, episode: OpportunityEpisode, rulepack_id: str = "v1") -> EventSet:
  277|         pack = RULEPACKS.get(rulepack_id)
  278|         if pack is None:
  279|             raise ValueError(
  280|                 f"EventEngine: unknown rulepack {rulepack_id!r} "
  281|                 f"(registered: {sorted(RULEPACKS)})"
  282|             )
  283| 
  284|         steps = list(episode.steps)
  285|         derived = resolved_derived(episode)   # rebuilt if stored observation-only
  286| 
  287|         raw: list[tuple[str, int, dict]] = []
  288|         for name in pack.detectors:
  289|             raw.extend(DETECTORS[name](episode.entry, steps, derived, pack.params))
  290| 
  291|         by_t = {s.obs.t: s.obs.bar_index for s in steps}
  292|         events = [
  293|             EpisodeEvent(episode_id=episode.episode_id, kind=kind, t=t,
  294|                          bar_index=by_t.get(t, -1), payload=payload)
  295|             for kind, t, payload in raw
  296|         ]
  297|         # Stable order so two runs serialize identically.
  298|         events.sort(key=lambda e: (e.t, e.kind, json.dumps(e.payload, sort_keys=True)))
  299| 
  300|         return EventSet(
  301|             episode_id=episode.episode_id,
  302|             instrument=episode.instrument,
  303|             rulepack_id=pack.rulepack_id,
  304|             rulepack_hash=pack.hash(),
  305|             engine_hash=engine_hash(),
  306|             protocol_id=episode.provenance.protocol_id,
  307|             events=events,
  308|         )

### research.episodes.schema:resolved_derived  (src/research/episodes/schema.py:249-258)
  249| def resolved_derived(episode: "OpportunityEpisode") -> list[Derived | None]:
  250|     """The episode's Derived layer, rebuilt if the corpus was stored observation-only.
  251| 
  252|     Single helper so every consumer (EventEngine, QueryEngine, …) treats lean and
  253|     cached corpora identically instead of each re-implementing the fallback.
  254|     """
  255|     derived = [s.derived for s in episode.steps]
  256|     if any(d is None for s, d in zip(episode.steps, derived) if s.obs.t >= 1):
  257|         return recompute_derived(episode.entry, [s.obs for s in episode.steps])
  258|     return derived

### research.episodes.schema:recompute_derived  (src/research/episodes/schema.py:261-314)
  261| def recompute_derived(entry: EntrySnapshot,
  262|                       observations: Sequence[Observation]) -> list[Derived | None]:
  263|     """Rebuild the `Derived` cache for a full observation timeline.
  264| 
  265|     Pure: same entry + same observations -> same output. The t=0 entry bar gets
  266|     None (a policy may not act on its own entry bar), matching the kernel's
  267|     no-lookahead contract. Excursions are running max/min over bars 1..t.
  268| 
  269|     NOT ROUNDED. Rounding here silently changed threshold comparisons: a path whose
  270|     true excursion is 0.9999999999998966 R rounds to exactly 1.0 at 8 dp, so a
  271|     consumer testing `mfe_r >= 1.0` fired a bar earlier than the audited kernel,
  272|     which compares raw price units. Rounding is a *serialization* concern; the
  273|     derived layer keeps full float64 precision.
  274|     """
  275|     risk = entry.risk_distance
  276|     if risk <= 0:
  277|         raise ValueError(f"recompute_derived: non-positive risk_distance ({risk})")
  278|     is_long = entry.direction == "long"
  279|     e = entry.entry_price
  280| 
  281|     out: list[Derived | None] = []
  282|     mfe = 0.0
  283|     mae = 0.0
  284|     for obs in observations:
  285|         if obs.t < 1:
  286|             out.append(None)
  287|             continue
  288|         high, low, close = obs.high, obs.low, obs.close
  289|         if is_long:
  290|             fav, adv = high - e, low - e
  291|             unreal = close - e
  292|         else:
  293|             fav, adv = e - low, e - high
  294|             unreal = e - close
  295|         if fav > mfe:
  296|             mfe = fav
  297|         if adv < mae:
  298|             mae = adv
  299|         dist_sl = abs(close - entry.sl_price)
  300|         dist_tp = abs(entry.tp_price - close) if entry.tp_price is not None else 0.0
  301|         out.append(Derived(
  302|             unrealized_pnl_raw=unreal,
  303|             unrealized_pnl_r=unreal / risk,
  304|             mfe_raw=mfe,
  305|             mae_raw=mae,
  306|             mfe_r=mfe / risk,
  307|             mae_r=mae / risk,
  308|             # how far the position has given back from its best point, in R
  309|             drawdown_from_peak_r=(mfe - unreal) / risk,
  310|             distance_to_sl_raw=dist_sl,
  311|             distance_to_tp_raw=dist_tp,
  312|             bars_held=obs.t,
  313|         ))
  314|     return out

### research.episodes.events:Rulepack.hash  (src/research/episodes/events.py:96-101)
   96|     def hash(self) -> str:
   97|         blob = json.dumps(
   98|             {"id": self.rulepack_id, "detectors": list(self.detectors), "params": self.params},
   99|             sort_keys=True, separators=(",", ":"),
  100|         )
  101|         return hashlib.sha256(blob.encode("utf-8")).hexdigest()[:32]
TRIVIAL (omitted, <= 4 lines): EventEngine.detect_many, engine_hash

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


============================== PACKET B-0183 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0183 (tier B) - root research.episodes.policy:PolicyEvaluator.evaluate_all
- Intended behaviour (spec):
  [research.episodes.policy] (authority: src/research/episodes/policy.py module docstring; substrate section 18)
  - PolicyEvaluator wraps research.measurement.forward_walk and contains NO exit logic of its own (no SL/TP comparison, tie-break or trailing ratchet); its labels must be field-identical to what clean_labels produces from the same units.
  - The Signal is reconstructed as in clean_labels.builder: atr = risk_distance, sl_atr_mult = 1.0, tp_atr_mult = |tp-entry|/risk. Multi-level exits (TP1/TP2 + partial, F-056) are a declared non-goal. The episode is never mutated.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): PolicyEvaluator.evaluate_all -> PolicyEvaluator.evaluate -> PolicyEvaluator._signal -> PolicyEvaluator._future -> _StepBar.__init__ -> policy_hash -> cost_model_hash -> evaluator_hash
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### research.episodes.policy:PolicyEvaluator.evaluate  (src/research/episodes/policy.py:149-223)
  149|     def evaluate(
  150|         self,
  151|         episode: OpportunityEpisode,
  152|         policy_id: str = GOVERNING_POLICY,
  153|         *,
  154|         tp_reward_mult: float | None = None,
  155|         with_horizon: bool = True,
  156|     ) -> LabelSet:
  157|         """Label one episode under `policy_id`.
  158| 
  159|         Args:
  160|             tp_reward_mult: override the episode's own TP geometry (in R). Used for
  161|                 stretch-target labels such as clean_labels' 3R TP2 head.
  162|             with_horizon: also compute the exit-agnostic excursion envelope.
  163|         """
  164|         if policy_id not in V1_POLICIES:
  165|             raise ValueError(
  166|                 f"PolicyEvaluator: policy {policy_id!r} is not in the OE_L1 v1 set "
  167|                 f"{V1_POLICIES}. Adding one requires a pre-registration, not a code edit "
  168|                 "(no second exit kernel)."
  169|             )
  170| 
  171|         entry = episode.entry
  172|         risk = entry.risk_distance
  173|         mult = tp_reward_mult if tp_reward_mult is not None else entry.tp_reward_mult
  174|         sig = self._signal(episode, mult)
  175|         future = self._future(episode)
  176| 
  177|         oc = forward_walk(
  178|             sig, future,
  179|             max_forward=self.max_forward,
  180|             trail_mult=self.trail_mult,
  181|             exit_model=policy_id,
  182|         )
  183| 
  184|         hz: dict[str, Any] = {}
  185|         if with_horizon:
  186|             # Unit geometry: the envelope never exits, so its TP multiple is inert.
  187|             env_sig = Signal(
  188|                 instrument=episode.instrument, timestamp=entry.timestamp,
  189|                 entry_index=entry.bar_index, direction=entry.direction,
  190|                 entry=entry.entry_price, sl_atr_mult=1.0, tp_atr_mult=1.0, atr=risk,
  191|             )
  192|             hz = horizon_excursion(env_sig, future, max_forward=self.max_forward)
  193| 
  194|         cost_frac = self.cost_bps / 10_000.0
  195|         cost_r = (cost_frac * entry.entry_price / risk) if risk > 0 else 0.0
  196| 
  197|         cfg = {
  198|             "max_forward": self.max_forward,
  199|             "trail_mult": self.trail_mult,
  200|             "tp_reward_mult": round(float(mult), 8),
  201|         }
  202|         return LabelSet(
  203|             episode_id=episode.episode_id,
  204|             instrument=episode.instrument,
  205|             exit_policy_id=policy_id,
  206|             exit_policy_hash=policy_hash(policy_id, cfg),
  207|             cost_model_hash=cost_model_hash(self.cost_bps),
  208|             evaluator_hash=evaluator_hash(),
  209|             protocol_id=episode.provenance.protocol_id,
  210|             outcome=oc.outcome,
  211|             rr_achieved=oc.rr_achieved,
  212|             mfe=oc.mfe,
  213|             mae=oc.mae,
  214|             duration_candles=oc.duration_candles,
  215|             time_to_tp=oc.time_to_tp,
  216|             time_to_failure=oc.time_to_failure,
  217|             reached_1r=oc.reached_1r,
  218|             mfe_r=round(oc.mfe / risk, 8) if risk > 0 else 0.0,
  219|             mae_r=round(oc.mae / risk, 8) if risk > 0 else 0.0,
  220|             rr_net=round(oc.rr_achieved - cost_r, 8),
  221|             cost_r=round(cost_r, 8),
  222|             horizon=hz,
  223|         )

### research.episodes.policy:PolicyEvaluator._signal  (src/research/episodes/policy.py:124-143)
  124|     def _signal(self, ep: OpportunityEpisode, tp_reward_mult: float | None) -> Signal:
  125|         entry = ep.entry
  126|         risk = entry.risk_distance
  127|         if risk <= 0:
  128|             raise ValueError(f"PolicyEvaluator: non-positive risk_distance ({risk})")
  129|         if tp_reward_mult is None or tp_reward_mult <= 0:
  130|             raise ValueError(
  131|                 f"PolicyEvaluator: episode {ep.episode_id} has no positive TP geometry; "
  132|                 "a target is required to label under an exit policy"
  133|             )
  134|         return Signal(
  135|             instrument=ep.instrument,
  136|             timestamp=entry.timestamp,
  137|             entry_index=entry.bar_index,
  138|             direction=entry.direction,
  139|             entry=entry.entry_price,
  140|             sl_atr_mult=1.0,          # risk_distance IS the unit -> 1R
  141|             tp_atr_mult=tp_reward_mult,
  142|             atr=risk,
  143|         )

### research.episodes.policy:_StepBar.__init__  (src/research/episodes/policy.py:105-111)
  105|     def __init__(self, obs: Observation):
  106|         self.index = obs.bar_index
  107|         self.high = obs.high
  108|         self.low = obs.low
  109|         self.close = obs.close
  110|         self.open = obs.open
  111|         self.volume = obs.volume
STUBS (callees outside this flow - signature + first docstring line only)
- research.measurement.forward_walk:forward_walk  src/research/measurement/forward_walk.py:80  `def forward_walk(`  - Forward-walk `future` bars; return a measured Outcome.
- research.measurement.forward_walk:horizon_excursion  src/research/measurement/forward_walk.py:362  `def horizon_excursion(signal: Signal, future: Sequence, *, max_forward: int = 40) -> dict:`  - [forensics Layer-2] EXIT-AGNOSTIC max favorable/adverse excursion over the horizon.
TRIVIAL (omitted, <= 4 lines): PolicyEvaluator.evaluate_all, PolicyEvaluator._future, policy_hash, cost_model_hash, evaluator_hash

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.sha256[2], research.contracts.Signal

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


============================== PACKET B-0184 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0184 (tier B) - root research.episodes.projectors.detection:project_stream
- Intended behaviour (spec):
  [research.episodes.projectors.detection] (authority: src/research/episodes/projectors/detection.py module docstring; F-022)
  - Takes ONLY entry GEOMETRY (timestamp, direction, entry, sl, tp) from opportunities.jsonl; every stream label goes to metadata.diagnostics and may not be read as truth. Canonical labels come from PolicyEvaluator re-walking the timeline.
  - Geometry extraction mirrors clean_labels.builder._geometry so both builders select the IDENTICAL unit population.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): project_stream -> project_record -> _geometry -> _finite -> _norm_ts -> _diagnostics -> build_episode -> compute_protocol_hash
- Called from: research.episodes.projectors.spine:entry_geometry_parity, research.episodes.projectors.spine:project_trade, scripts.research.build_episodes:main
KNOWN (already recorded - do NOT re-report these):
- F-076: 9 SMC primitives (order block, FVG, breaker, mitigation, PDH/PDL, EQH/EQL, CHoCH) are now canonical features — schema 39→48 (v4.0→v5.0), all

CODE (only these functions are under review; STUBS are context only)
### research.episodes.projectors.detection:project_stream  (src/research/episodes/projectors/detection.py:130-164)
  130| def project_stream(
  131|     records: Iterable[dict],
  132|     candles: Sequence,
  133|     ts_to_idx: dict[str, int],
  134|     *,
  135|     instrument: str,
  136|     max_forward: int = MAX_FORWARD,
  137|     max_units: int | None = None,
  138|     protocol_hash: str | None = None,
  139|     cache_derived: bool = True,
  140|     **build_kwargs: Any,
  141| ) -> tuple[list[OpportunityEpisode], dict[str, int]]:
  142|     """Project a whole stream. Returns (episodes, skip counts)."""
  143|     episodes: list[OpportunityEpisode] = []
  144|     skips: dict[str, int] = {}
  145|     for rec in records:
  146|         if max_units is not None and len(episodes) >= max_units:
  147|             break
  148|         if "entry" not in rec or "timestamp" not in rec:
  149|             skips["not_opportunity"] = skips.get("not_opportunity", 0) + 1
  150|             continue
  151|         if rec.get("instrument") and str(rec["instrument"]) != instrument:
  152|             skips["wrong_instrument"] = skips.get("wrong_instrument", 0) + 1
  153|             continue
  154|         ep, reason = project_record(
  155|             rec, candles, ts_to_idx, instrument=instrument, max_forward=max_forward,
  156|             protocol_hash=protocol_hash, cache_derived=cache_derived, **build_kwargs,
  157|         )
  158|         if reason is not None:
  159|             key = reason.split(":")[0]
  160|             skips[key] = skips.get(key, 0) + 1
  161|             continue
  162|         assert ep is not None
  163|         episodes.append(ep)
  164|     return episodes, skips

### research.episodes.projectors.detection:project_record  (src/research/episodes/projectors/detection.py:66-127)
   66| def project_record(
   67|     rec: dict,
   68|     candles: Sequence,
   69|     ts_to_idx: dict[str, int],
   70|     *,
   71|     instrument: str,
   72|     max_forward: int = MAX_FORWARD,
   73|     protocol_hash: str | None = None,
   74|     cache_derived: bool = True,
   75|     **build_kwargs: Any,
   76| ) -> tuple[OpportunityEpisode | None, str | None]:
   77|     """Project one stream record. Returns (episode, skip_reason).
   78| 
   79|     Skip reasons use the same vocabulary as clean_labels' builder so the two
   80|     funnels can be compared line for line.
   81|     """
   82|     geom = _geometry(rec)
   83|     if geom is None:
   84|         return None, "bad_geometry"
   85|     entry_price, sl, tp, direction = geom
   86| 
   87|     ts = _norm_ts(rec["timestamp"])
   88|     idx = ts_to_idx.get(ts)
   89|     if idx is None:
   90|         return None, "no_candle_ts"
   91|     if idx + 1 >= len(candles):
   92|         return None, "no_future_bars"
   93| 
   94|     feats = rec.get("features")
   95|     entry = EntrySnapshot(
   96|         bar_index=idx,
   97|         timestamp=ts,
   98|         direction=direction,
   99|         entry_price=entry_price,
  100|         sl_price=sl,
  101|         tp_price=tp,
  102|         atr_entry=float(rec["atr"]) if _finite(rec.get("atr")) else None,
  103|         engine_scores=rec.get("scores") if isinstance(rec.get("scores"), dict) else None,
  104|         feature_vector=None,   # joined by bar_index on demand — not stored (substrate §7)
  105|         generator_config=None,
  106|     )
  107| 
  108|     metadata: dict[str, Any] = {
  109|         "diagnostics": _diagnostics(rec),
  110|         "has_stream_features": isinstance(feats, dict) and bool(feats),
  111|     }
  112| 
  113|     try:
  114|         ep = build_episode(
  115|             instrument=instrument,
  116|             population=POPULATION,
  117|             entry=entry,
  118|             candles=candles,
  119|             max_forward=max_forward,
  120|             metadata=metadata,
  121|             cache_derived=cache_derived,
  122|             protocol_hash=protocol_hash,
  123|             **build_kwargs,
  124|         )
  125|     except ValueError as exc:
  126|         return None, f"build_error:{type(exc).__name__}"
  127|     return ep, None

### research.episodes.projectors.detection:_geometry  (src/research/episodes/projectors/detection.py:38-53)
   38| def _geometry(rec: dict) -> tuple[float, float, float | None, str] | None:
   39|     """(entry, sl, tp, direction) or None. Mirrors clean_labels.builder._geometry."""
   40|     if not all(k in rec for k in ("entry", "sl", "direction", "timestamp")):
   41|         return None
   42|     if not _finite(rec["entry"]) or not _finite(rec["sl"]):
   43|         return None
   44|     entry = float(rec["entry"])
   45|     sl = float(rec["sl"])
   46|     if abs(entry - sl) <= 0:
   47|         return None
   48|     direction = str(rec["direction"]).lower()
   49|     if direction not in ("long", "short"):
   50|         return None
   51|     tp_raw = rec.get("tp", rec.get("tp1"))
   52|     tp = float(tp_raw) if _finite(tp_raw) else None
   53|     return entry, sl, tp, direction

### research.episodes.projectors.detection:_diagnostics  (src/research/episodes/projectors/detection.py:56-63)
   56| def _diagnostics(rec: dict) -> dict[str, Any]:
   57|     """Quarantine the stream's own labels. Diagnostic only — never primary (F-022)."""
   58|     diag = {k: rec[k] for k in _STREAM_DIAGNOSTIC_KEYS if k in rec}
   59|     diag["_warning"] = (
   60|         "F-022: detection-stream labels are ~36.8% self-consistent. "
   61|         "Never use as primary truth; derive labels via PolicyEvaluator."
   62|     )
   63|     return diag

### research.episodes.builder:build_episode  (src/research/episodes/builder.py:55-156)
   55| def build_episode(
   56|     *,
   57|     instrument: str,
   58|     population: str,
   59|     entry: EntrySnapshot,
   60|     candles: Sequence,
   61|     max_forward: int = MAX_FORWARD,
   62|     timeframe: str = TIMEFRAME,
   63|     candle_source: str = "",
   64|     candle_source_hash: str = "",
   65|     feature_schema_hash: str = "",
   66|     source_run_id: str = "",
   67|     metadata: dict[str, Any] | None = None,
   68|     cache_derived: bool = True,
   69|     protocol_hash: str | None = None,
   70| ) -> OpportunityEpisode:
   71|     """Build one canonical episode.
   72| 
   73|     Args:
   74|         entry: frozen decision context. `entry.bar_index` must index into `candles`.
   75|         candles: the FULL instrument candle sequence (indexable, bars carry
   76|             .timestamp/.open/.high/.low/.close/.volume/.index).
   77|         max_forward: number of post-entry bars to capture. The timeline is
   78|             therefore at most `1 + max_forward` steps (t=0 .. t=max_forward).
   79|         cache_derived: store the recomputable Derived layer inline. Set False for
   80|             observation-minimal storage on large populations.
   81| 
   82|     Raises:
   83|         ValueError: on out-of-range entry index, zero risk distance, or a candle
   84|             sequence whose global indices disagree with their positions.
   85|     """
   86|     i0 = entry.bar_index
   87|     if i0 < 0 or i0 >= len(candles):
   88|         raise ValueError(
   89|             f"build_episode: entry.bar_index {i0} out of range (n_candles={len(candles)})"
   90|         )
   91|     if entry.risk_distance <= 0:
   92|         raise ValueError(
   93|             f"build_episode: non-positive risk_distance "
   94|             f"(entry={entry.entry_price}, sl={entry.sl_price})"
   95|         )
   96|     if entry.direction not in ("long", "short"):
   97|         raise ValueError(f"build_episode: bad direction {entry.direction!r}")
   98|     if max_forward < 0:
   99|         raise ValueError(f"build_episode: negative max_forward ({max_forward})")
  100| 
  101|     window = candles[i0 : i0 + 1 + max_forward]
  102|     if not window:
  103|         raise ValueError(f"build_episode: empty window at entry index {i0}")
  104| 
  105|     observations: list[Observation] = []
  106|     for t, bar in enumerate(window):
  107|         # Global index is load-bearing: it joins to the feature matrix and it is
  108|         # what the kernel's no-lookahead guard compares against. If a caller hands
  109|         # us a re-indexed slice, fail loudly rather than emit a mislabelled episode.
  110|         bar_index = int(getattr(bar, "index", i0 + t))
  111|         if bar_index != i0 + t:
  112|             raise ValueError(
  113|                 f"build_episode: candle index mismatch at t={t} — bar.index={bar_index}, "
  114|                 f"expected {i0 + t}. Pass the full candle sequence, not a slice."
  115|             )
  116|         observations.append(Observation(
  117|             t=t,
  118|             bar_index=bar_index,
  119|             timestamp=_norm_ts(getattr(bar, "timestamp", "")),
  120|             open=float(bar.open),
  121|             high=float(bar.high),
  122|             low=float(bar.low),
  123|             close=float(bar.close),
  124|             volume=float(getattr(bar, "volume", 0.0) or 0.0),
  125|         ))
  126| 
  127|     derived = recompute_derived(entry, observations) if cache_derived else [None] * len(observations)
  128|     steps = [EpisodeStep(obs=o, derived=d) for o, d in zip(observations, derived)]
  129| 
  130|     prov = EpisodeProvenance(
  131|         protocol_id=PROTOCOL_ID,
  132|         protocol_hash=protocol_hash or compute_protocol_hash({"instrument": instrument}),
  133|         builder_id=BUILDER_ID,
  134|         builder_hash=builder_hash(),
  135|         candle_source=candle_source,
  136|         candle_source_hash=candle_source_hash,
  137|         feature_schema_hash=feature_schema_hash,
  138|         entry_geometry_hash=entry_geometry_hash(entry),
  139|         pit_status=PIT_STATUS,
  140|         source_run_id=source_run_id,
  141|         created_utc=datetime.now(timezone.utc).isoformat(),
  142|     )
  143| 
  144|     return OpportunityEpisode(
  145|         episode_id=episode_id(
  146|             instrument, entry.timestamp, entry.direction,
  147|             entry.entry_price, entry.sl_price, population,
  148|         ),
  149|         population=population,
  150|         instrument=instrument,
  151|         timeframe=timeframe,
  152|         entry=entry,
  153|         steps=steps,
  154|         provenance=prov,
  155|         metadata=dict(metadata or {}),
  156|     )

### research.episodes.protocol:compute_protocol_hash  (src/research/episodes/protocol.py:165-171)
  165| def compute_protocol_hash(extra: dict[str, Any] | None = None) -> str:
  166|     """Stable SHA-256 over freeze_block (+ optional scope, e.g. instrument)."""
  167|     payload = freeze_block()
  168|     if extra:
  169|         payload = {**payload, "extra": extra}
  170|     blob = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
  171|     return hashlib.sha256(blob).hexdigest()
STUBS (callees outside this flow - signature + first docstring line only)
- research.episodes.schema:recompute_derived  src/research/episodes/schema.py:261  `def recompute_derived(entry: EntrySnapshot,`  - Rebuild the `Derived` cache for a full observation timeline.
- research.episodes.builder:builder_hash  src/research/episodes/builder.py:40  `def builder_hash() -> str:`  - SHA-256 of this module's source — pins which code produced an episode.
- research.episodes.schema:entry_geometry_hash  src/research/episodes/schema.py:238  `def entry_geometry_hash(entry: EntrySnapshot) -> str:`
- research.episodes.schema:episode_id  src/research/episodes/schema.py:226  `def episode_id(instrument: str, timestamp: str, direction: str,`  - Deterministic identity.
- research.episodes.protocol:freeze_block  src/research/episodes/protocol.py:116  `def freeze_block() -> dict[str, Any]:`  - Machine-readable freeze payload (hashed into the protocol hash).
TRIVIAL (omitted, <= 4 lines): _finite, _norm_ts

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.sha256[2], research.episodes.schema.EntrySnapshot, research.episodes.schema.EpisodeProvenance, research.episodes.schema.EpisodeStep, research.episodes.schema.Observation, research.episodes.schema.OpportunityEpisode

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


============================== PACKET B-0185 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0185 (tier B) - root research.episodes.projectors.spine:read_ledger
- Intended behaviour (spec):
  [research.episodes.projectors.spine] (authority: src/research/episodes/projectors/spine.py module docstring)
  - OFFLINE ONLY: reads {INSTRUMENT}_trades.csv after the fact; nothing in TradeJournal or the backtest hot loop writes an episode.
  - TradePathStats (mfe_price/mae_price/bars_to_peak/bars_to_trough) is NOT persisted per trade in the CSV (only aggregate percentiles in summary.json); probe_ledger() reports this and per-trade MFE/MAE parity is not executable.
  - candle_idx is offset +1 from opened_at (measured uniformly on the reference run); the join must account for it.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): read_ledger -> probe_ledger [i] -> project_ledger [i] -> project_trade -> entry_geometry_parity [i] -> aggregate_path_parity [i] -> _f
- Called from: scripts.research.build_episodes:main

CODE (only these functions are under review; STUBS are context only)
### research.episodes.projectors.spine:probe_ledger  (src/research/episodes/projectors/spine.py:67-92)
   67| def probe_ledger(rows: Sequence[dict[str, str]]) -> dict[str, Any]:
   68|     """Report what the ledger can and cannot support. Never synthesizes a field.
   69| 
   70|     Run this BEFORE building a corpus: it is the difference between "the parity
   71|     floor passed" and "the parity floor was silently skipped".
   72|     """
   73|     cols = set(rows[0]) if rows else set()
   74|     missing_required = [c for c in REQUIRED_COLUMNS if c not in cols]
   75|     path_oracle = [c for c in PATH_ORACLE_COLUMNS if c in cols]
   76| 
   77|     return {
   78|         "n_rows": len(rows),
   79|         "n_columns": len(cols),
   80|         "required_present": not missing_required,
   81|         "missing_required": missing_required,
   82|         "path_oracle_present": bool(path_oracle),
   83|         "path_oracle_columns_found": path_oracle,
   84|         "per_trade_path_parity_executable": bool(path_oracle),
   85|         "diagnostics_present": sorted(c for c in LEDGER_DIAGNOSTIC_COLUMNS if c in cols),
   86|         "note": (
   87|             "TradePathStats is computed in the hot loop but not emitted by "
   88|             "TradeJournal.to_csv_rows(); it survives only as aggregate percentiles in "
   89|             "{INSTRUMENT}_summary.json -> distribution.metrics_v2.survival. Per-trade "
   90|             "MFE/MAE parity is therefore NOT executable against this artifact."
   91|         ) if not path_oracle else "per-trade path oracle available",
   92|     }

### research.episodes.projectors.spine:project_ledger  (src/research/episodes/projectors/spine.py:171-195)
  171| def project_ledger(
  172|     rows: Iterable[dict[str, str]],
  173|     candles: Sequence,
  174|     ts_to_idx: dict[str, int],
  175|     *,
  176|     instrument: str,
  177|     max_forward: int = MAX_FORWARD,
  178|     protocol_hash: str | None = None,
  179|     cache_derived: bool = True,
  180|     **build_kwargs: Any,
  181| ) -> tuple[list[OpportunityEpisode], dict[str, int]]:
  182|     episodes: list[OpportunityEpisode] = []
  183|     skips: dict[str, int] = {}
  184|     for row in rows:
  185|         ep, reason = project_trade(
  186|             row, candles, ts_to_idx, instrument=instrument, max_forward=max_forward,
  187|             protocol_hash=protocol_hash, cache_derived=cache_derived, **build_kwargs,
  188|         )
  189|         if reason is not None:
  190|             key = reason.split(":")[0]
  191|             skips[key] = skips.get(key, 0) + 1
  192|             continue
  193|         assert ep is not None
  194|         episodes.append(ep)
  195|     return episodes, skips

### research.episodes.projectors.spine:project_trade  (src/research/episodes/projectors/spine.py:95-168)
   95| def project_trade(
   96|     row: dict[str, str],
   97|     candles: Sequence,
   98|     ts_to_idx: dict[str, int],
   99|     *,
  100|     instrument: str,
  101|     max_forward: int = MAX_FORWARD,
  102|     protocol_hash: str | None = None,
  103|     cache_derived: bool = True,
  104|     **build_kwargs: Any,
  105| ) -> tuple[OpportunityEpisode | None, str | None]:
  106|     """Project one ledger row. Returns (episode, skip_reason)."""
  107|     missing = [c for c in REQUIRED_COLUMNS if not row.get(c)]
  108|     if missing:
  109|         return None, f"missing_columns:{'|'.join(missing)}"
  110| 
  111|     direction = str(row["direction"]).strip().lower()
  112|     if direction not in ("long", "short"):
  113|         return None, "bad_direction"
  114| 
  115|     entry_price, sl = _f(row["entry_raw"]), _f(row["sl"])
  116|     if entry_price is None or sl is None or abs(entry_price - sl) <= 0:
  117|         return None, "bad_geometry"
  118| 
  119|     ts = _norm_ts(row["opened_at"])
  120|     idx = ts_to_idx.get(ts)
  121|     if idx is None:
  122|         return None, "no_candle_ts"
  123|     if idx + 1 >= len(candles):
  124|         return None, "no_future_bars"
  125| 
  126|     # Single TP by contract: the spine's TP2 is preserved as a diagnostic, never
  127|     # folded into the canonical geometry (OE_L1 is single-TP — see module docstring).
  128|     tp1 = _f(row.get("tp1"))
  129| 
  130|     ledger: dict[str, Any] = {c: row[c] for c in LEDGER_DIAGNOSTIC_COLUMNS if c in row}
  131|     ledger["_warning"] = (
  132|         "Spine outcome under a MULTI-LEVEL, STOP-MOVING exit model (TP1/TP2 + "
  133|         "partial_tp_fraction, F-056). Not comparable to an OE_L1 single-TP LabelSet."
  134|     )
  135|     declared_idx = _f(row.get("candle_idx"))
  136|     if declared_idx is not None:
  137|         # Advisory only. Measured uniformly +1 on the reference run; carried so a
  138|         # future change of convention shows up in the corpus instead of silently.
  139|         ledger["candle_idx_offset_vs_timestamp"] = int(declared_idx) - idx
  140| 
  141|     entry = EntrySnapshot(
  142|         bar_index=idx,
  143|         timestamp=ts,
  144|         direction=direction,
  145|         entry_price=entry_price,
  146|         sl_price=sl,
  147|         tp_price=tp1,
  148|         atr_entry=_f(row.get("live_atr")),
  149|         engine_scores=None,
  150|         feature_vector=None,     # joined by bar_index on demand
  151|         generator_config=None,
  152|     )
  153| 
  154|     try:
  155|         ep = build_episode(
  156|             instrument=instrument,
  157|             population=POPULATION,
  158|             entry=entry,
  159|             candles=candles,
  160|             max_forward=max_forward,
  161|             metadata={"ledger": ledger, "trade_id": row.get("trade_id", "")},
  162|             cache_derived=cache_derived,
  163|             protocol_hash=protocol_hash,
  164|             **build_kwargs,
  165|         )
  166|     except ValueError as exc:
  167|         return None, f"build_error:{type(exc).__name__}"
  168|     return ep, None

### research.episodes.projectors.spine:entry_geometry_parity  (src/research/episodes/projectors/spine.py:201-232)
  201| def entry_geometry_parity(episodes: Sequence[OpportunityEpisode],
  202|                           rows: Sequence[dict[str, str]],
  203|                           candles: Sequence) -> dict[str, Any]:
  204|     """Every projected entry must reproduce its ledger row exactly.
  205| 
  206|     This is what validates the JOIN — that episode i really is trade i, anchored on
  207|     the right bar. It is a precondition for any downstream path claim.
  208|     """
  209|     by_id = {r["trade_id"]: r for r in rows}
  210|     mismatches: list[dict[str, Any]] = []
  211| 
  212|     for ep in episodes:
  213|         r = by_id.get(ep.metadata.get("trade_id", ""))
  214|         if r is None:
  215|             mismatches.append({"episode_id": ep.episode_id, "reason": "no_ledger_row"})
  216|             continue
  217|         e = ep.entry
  218|         checks = {
  219|             "direction": e.direction == str(r["direction"]).lower(),
  220|             "entry_price": e.entry_price == _f(r["entry_raw"]),
  221|             "sl_price": e.sl_price == _f(r["sl"]),
  222|             "timestamp": e.timestamp == _norm_ts(r["opened_at"]),
  223|             # the join itself: t=0 must BE the bar the ledger names
  224|             "anchor_bar": _norm_ts(getattr(candles[e.bar_index], "timestamp", "")) ==
  225|                           _norm_ts(r["opened_at"]),
  226|         }
  227|         failed = [k for k, ok in checks.items() if not ok]
  228|         if failed:
  229|             mismatches.append({"trade_id": r["trade_id"], "failed": failed})
  230| 
  231|     return {"n": len(episodes), "n_mismatch": len(mismatches),
  232|             "mismatches": mismatches[:10], "ok": not mismatches}

### research.episodes.projectors.spine:aggregate_path_parity  (src/research/episodes/projectors/spine.py:235-306)
  235| def aggregate_path_parity(episodes: Sequence[OpportunityEpisode],
  236|                           rows: Sequence[dict[str, str]],
  237|                           survival: dict[str, Any],
  238|                           *, tol: float = 1e-6) -> dict[str, Any]:
  239|     """Episode-derived MFE/MAE percentiles vs `metrics_v2.survival` from the summary.
  240| 
  241|     This is a WEAKER check than the per-trade floor the plan asked for, because the
  242|     per-trade oracle is not persisted (see `probe_ledger`). It is reported as such:
  243|     an aggregate agreement over n=11 is corroboration, not proof.
  244| 
  245|     Excursions are truncated at each trade's realized `duration_candles`, because
  246|     `TradePathStats` stopped tracking at close while an episode keeps walking.
  247|     """
  248|     from research.episodes.schema import resolved_derived
  249| 
  250|     by_id = {r["trade_id"]: r for r in rows}
  251|     mfe_rr: list[float] = []
  252|     mae_rr: list[float] = []
  253|     peaks: list[int] = []
  254| 
  255|     for ep in episodes:
  256|         r = by_id.get(ep.metadata.get("trade_id", ""))
  257|         if r is None:
  258|             continue
  259|         dur = int(_f(r.get("duration_candles")) or 0)
  260|         if dur <= 0:
  261|             continue
  262|         derived = resolved_derived(ep)
  263|         risk = ep.entry.risk_distance
  264|         best_mfe, best_mae, peak_bar = 0.0, 0.0, 0
  265|         for step, d in zip(ep.steps, derived):
  266|             if d is None or step.obs.t > dur:
  267|                 continue
  268|             if d.mfe_raw > best_mfe:
  269|                 best_mfe, peak_bar = d.mfe_raw, step.obs.t
  270|             best_mae = min(best_mae, d.mae_raw)
  271|         mfe_rr.append(best_mfe / risk)
  272|         mae_rr.append(best_mae / risk)
  273|         peaks.append(peak_bar)
  274| 
  275|     def _pct(xs: list[float], p: float) -> float | None:
  276|         if not xs:
  277|             return None
  278|         s = sorted(xs)
  279|         k = max(0, min(len(s) - 1, int(round((len(s) - 1) * p))))
  280|         return s[k]
  281| 
  282|     derived_stats = {
  283|         "mfe_rr_p50": _pct(mfe_rr, 0.50),
  284|         "mfe_rr_p90": _pct(mfe_rr, 0.90),
  285|         "mae_rr_p50": _pct(mae_rr, 0.50),
  286|         "mae_rr_p90": _pct(mae_rr, 0.90),
  287|         "median_bars_to_peak": _pct([float(p) for p in peaks], 0.50),
  288|     }
  289|     comparison = {
  290|         k: {"episode_derived": derived_stats[k],
  291|             "ledger_summary": survival.get(k),
  292|             "delta": (None if derived_stats[k] is None or survival.get(k) is None
  293|                       else round(derived_stats[k] - float(survival[k]), 8))}
  294|         for k in derived_stats
  295|     }
  296|     agree = [k for k, v in comparison.items()
  297|              if v["delta"] is not None and abs(v["delta"]) <= tol]
  298| 
  299|     return {
  300|         "n": len(mfe_rr),
  301|         "strength": "AGGREGATE_ONLY — per-trade oracle not persisted (see probe_ledger)",
  302|         "comparison": comparison,
  303|         "n_agree": len(agree),
  304|         "n_compared": sum(1 for v in comparison.values() if v["delta"] is not None),
  305|         "agreeing_keys": agree,
  306|     }

### research.episodes.projectors.spine:_f  (src/research/episodes/projectors/spine.py:54-59)
   54| def _f(v: Any) -> float | None:
   55|     try:
   56|         f = float(v)
   57|     except (TypeError, ValueError):
   58|         return None
   59|     return f
STUBS (callees outside this flow - signature + first docstring line only)
- research.episodes.builder:_norm_ts  src/research/episodes/builder.py:48  `def _norm_ts(value: Any) -> str:`  - Canonical timestamp string. Mirrors clean_labels.builder._norm_ts.
- research.episodes.builder:build_episode  src/research/episodes/builder.py:55  `def build_episode(`  - Build one canonical episode.
- research.episodes.schema:resolved_derived  src/research/episodes/schema.py:249  `def resolved_derived(episode: "OpportunityEpisode") -> list[Derived | None]:`  - The episode's Derived layer, rebuilt if the corpus was stored observation-only.
TRIVIAL (omitted, <= 4 lines): read_ledger

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
_pct, research.episodes.schema.EntrySnapshot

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

