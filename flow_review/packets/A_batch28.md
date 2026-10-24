
============================== PACKET A-0154 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0154 (tier A) - root features.crt_state_resolver:create_resolver
- Intended behaviour (spec):
  [features] (authority: CLAUDE.md 4 (no lookahead; schema hash is load-bearing), F-029, F-051, F-061, F-107, F-118)
  - Features must be point-in-time (no future bars); centered swings are known non-PIT (F-051).
  - Canonical vector order/length is pinned by the schema hash; a change requires re-baselining.
  - `atr` is close-relative; price-unit ATR is atr*close. Names must match their values (F-107).
  - Pattern/geometry quantities have ONE producer (candle_math / derived_math); local re-derivations are defects (F-046, F-047).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): CRTStateResolver._validate_predicates -> _clause_states_and_link -> CRTStateResolver._resolve_enabled_links [i] -> CRTStateResolver._apply_link_filter [i] -> CRTStateResolver._compute_required_when_features [i] -> CRTStateResolver._index_when_features [i] -> CRTStateResolver._resolve_waivers [i]
- Called from: features.crt_state_resolver:CRTStateResolver.__init__
KNOWN (already recorded - do NOT re-report these):
- F-069: CRTStateResolver cannot reach engine parity through configuration alone — EXPANSION entry uses a structurally different construction, not a 
- F-071: The committed repository was not the running system — 239 of 476 `src/` modules (50.2%), the entire Semantic OS, all CI, and the pre-commit 
- F-074: DISPLACEMENT is now a directional impulse away from the swept side — unsigned energy is no longer a legal SWEEP→DISPLACEMENT

CODE (only these functions are under review; STUBS are context only)
### features.crt_state_resolver:CRTStateResolver._validate_predicates  (src/features/crt_state_resolver.py:1365-1436)
 1365|     def _validate_predicates(self) -> None:
 1366|         """Validate that all predicate references match known feature states.
 1367| 
 1368|         Raises PredicateValidationError on first mismatch.
 1369|         """
 1370|         stateful = set(self._encoder.stateful_features)
 1371|         declared: dict[str, set[str]] = {}
 1372|         # EPIC-84 KEPT: "feature_states" is deliberately NOT in required_keys
 1373|         # (_load_config below — version/states/valid_transitions/thresholds
 1374|         # are) — a config declaring none legitimately has nothing to validate.
 1375|         for fname, snames in self._config.get("feature_states", {}).items():
 1376|             declared[fname] = set(snames)
 1377|             if fname not in stateful:
 1378|                 raise PredicateValidationError(
 1379|                     f"feature_states '{fname}' is not a declared stateful feature "
 1380|                     "in market_ontology.yaml"
 1381|                 )
 1382|             # Validate each state name against the ontology's declared states
 1383|             sf = self._encoder.spec(fname)
 1384|             actual_states = set(sf.value_to_state.values())
 1385|             for sn in snames:
 1386|                 if sn not in actual_states:
 1387|                     # Check if it's a valid state (might be a state name that exists)
 1388|                     raise PredicateValidationError(
 1389|                         f"State '{sn}' for feature '{fname}' not found in ontology. "
 1390|                         f"Valid states: {sorted(actual_states)}"
 1391|                     )
 1392| 
 1393|         # Validate each state's predicates. UNFILTERED on purpose: a clause
 1394|         # belonging to a disabled link is validated exactly like a baseline one.
 1395|         known_links = set(self._links_registry.get("links", {}))
 1396|         known_state_names = {s.name for s in CRTState}
 1397|         seen_names: set[str] = set()
 1398|         for state_def in self._config["states"]:
 1399|             name = state_def["name"]
 1400|             # Phase F1 (2026-08-31): an unknown/typo'd state name previously degraded
 1401|             # silently -- _find_state_def(name) returns {} on a miss, and
 1402|             # _predicates_match({}, ...) treats an empty `when` as unconditionally TRUE.
 1403|             # A misspelled 'RANGE' here would make RESOLUTION fire on every bar. Fail
 1404|             # closed instead, same discipline _clause_states_and_link already applies to
 1405|             # `when:` clauses ("a malformed clause is never silently treated as
 1406|             # no predicate").
 1407|             if name not in known_state_names:
 1408|                 raise PredicateValidationError(
 1409|                     f"CRT state definition {name!r} is not a real CRTState member "
 1410|                     f"(known: {sorted(known_state_names)})"
 1411|                 )
 1412|             if name in seen_names:
 1413|                 raise PredicateValidationError(
 1414|                     f"CRT state {name!r} is declared more than once in 'states'"
 1415|                 )
 1416|             seen_names.add(name)
 1417|             when = state_def.get("when", {})
 1418|             for fname, clause in when.items():
 1419|                 allowed_states, link_id = _clause_states_and_link(clause)
 1420|                 if link_id is not None and link_id not in known_links:
 1421|                     raise PredicateValidationError(
 1422|                         f"CRT state '{name}': clause for '{fname}' names unknown link "
 1423|                         f"{link_id!r} (declared: {sorted(known_links) or 'none'})"
 1424|                     )
 1425|                 if fname not in declared:
 1426|                     raise PredicateValidationError(
 1427|                         f"CRT state '{name}': feature '{fname}' not in feature_states block "
 1428|                         f"(valid: {sorted(declared)})"
 1429|                     )
 1430|                 for sname in allowed_states:
 1431|                     if sname not in declared[fname]:
 1432|                         actual = declared.get(fname, set())
 1433|                         raise PredicateValidationError(
 1434|                             f"CRT state '{name}': state '{sname}' not valid for feature "
 1435|                             f"'{fname}' (valid: {sorted(actual)})"
 1436|                         )

### features.crt_state_resolver:_clause_states_and_link  (src/features/crt_state_resolver.py:357-386)
  357| def _clause_states_and_link(value) -> tuple[list[str], str | None]:
  358|     """Normalise one `when:` clause value into (allowed_states, link_id).
  359| 
  360|     Two accepted forms, so link tags live NEXT TO the clause they gate rather
  361|     than in a parallel table that could drift out of step with it:
  362| 
  363|         retest_flag: [RetestActive]                          # baseline, always on
  364|         change_of_character: {states: [BullishCHoCH], link: LINK-001}   # link-gated
  365| 
  366|     A baseline clause returns link_id None. Anything else raises, so a
  367|     malformed clause is never silently treated as "no predicate".
  368|     """
  369|     if isinstance(value, Mapping):
  370|         states = value.get("states")
  371|         link = value.get("link")
  372|         if not isinstance(states, (list, tuple)) or not states:
  373|             raise PredicateValidationError(
  374|                 f"link-gated clause must carry a non-empty `states` list, got {value!r}"
  375|             )
  376|         if not isinstance(link, str) or not link.strip():
  377|             raise PredicateValidationError(
  378|                 f"link-gated clause must carry a `link` id, got {value!r}"
  379|             )
  380|         return list(states), link.strip()
  381|     if isinstance(value, (list, tuple)):
  382|         return list(value), None
  383|     raise PredicateValidationError(
  384|         f"`when:` clause must be a list of state names or a "
  385|         f"{{states, link}} mapping, got {type(value).__name__}: {value!r}"
  386|     )

### features.crt_state_resolver:CRTStateResolver._resolve_enabled_links  (src/features/crt_state_resolver.py:1460-1498)
 1460|     def _resolve_enabled_links(
 1461|         self, variant: str | None, links: Iterable[str] | None
 1462|     ) -> tuple[str | None, frozenset[str]]:
 1463|         """Resolve (variant_id, enabled_links). Default is EVERY LINK OFF.
 1464| 
 1465|         `variant` and `links` are mutually exclusive: accepting both would make
 1466|         the resolved set depend on a precedence rule nobody declared.
 1467|         """
 1468|         if variant is not None and links is not None:
 1469|             raise ConfigLoadError(
 1470|                 "pass `variant` or `links`, not both -- their precedence is undeclared"
 1471|             )
 1472|         known = set(self._links_registry.get("links", {}))
 1473|         if links is not None:
 1474|             requested = {str(x).strip() for x in links}
 1475|             unknown = sorted(requested - known)
 1476|             if unknown:
 1477|                 raise ConfigLoadError(
 1478|                     f"unknown link id(s) {unknown}; declared: {sorted(known) or 'none'}"
 1479|                 )
 1480|             return None, frozenset(requested)
 1481|         if variant is not None:
 1482|             variants = self._links_registry.get("variants", {})
 1483|             if variant not in variants:
 1484|                 raise ConfigLoadError(
 1485|                     f"unknown variant {variant!r}; declared: {sorted(variants) or 'none'}"
 1486|                 )
 1487|             spec = variants[variant] or {}
 1488|             # EPIC-84 KEPT: a variant declaring no `links` legitimately enables
 1489|             # zero optional links — a meaningful empty state, and the
 1490|             # requested set is validated (unknown ids raise) right below.
 1491|             requested = {str(x).strip() for x in (spec.get("links") or [])}
 1492|             unknown = sorted(requested - known)
 1493|             if unknown:
 1494|                 raise ConfigLoadError(
 1495|                     f"variant {variant!r} names unknown link id(s) {unknown}"
 1496|                 )
 1497|             return variant, frozenset(requested)
 1498|         return None, frozenset()

### features.crt_state_resolver:CRTStateResolver._apply_link_filter  (src/features/crt_state_resolver.py:1500-1514)
 1500|     def _apply_link_filter(self) -> None:
 1501|         """Rewrite each state's `when` to the clauses active for this variant.
 1502| 
 1503|         Untagged clauses are baseline and always survive; a tagged clause
 1504|         survives only when its link is enabled. Values are normalised to plain
 1505|         lists so every downstream reader stays unchanged.
 1506|         """
 1507|         for state_def in self._config["states"]:
 1508|             when = state_def.get("when") or {}
 1509|             resolved: dict[str, list[str]] = {}
 1510|             for fname, clause in when.items():
 1511|                 allowed_states, link_id = _clause_states_and_link(clause)
 1512|                 if link_id is None or link_id in self._enabled_links:
 1513|                     resolved[fname] = allowed_states
 1514|             state_def["when"] = resolved

### features.crt_state_resolver:CRTStateResolver._compute_required_when_features  (src/features/crt_state_resolver.py:1516-1538)
 1516|     def _compute_required_when_features(self) -> frozenset[str]:
 1517|         """Features every `resolve()` caller must supply, for THIS variant.
 1518| 
 1519|         Computed AFTER link filtering, because a link can add a clause and so
 1520|         change the set (13 features with LINK-001 off, 14 with it on). A set
 1521|         frozen before link resolution would simply be wrong for some variants.
 1522| 
 1523|         Within a fixed link set the requirement is geometry-INDEPENDENT: it does
 1524|         not vary with `sweep_geometry`. Two reasons, and the first is commonly
 1525|         gotten backwards --
 1526|           (1) the htf_range skip at the state loop is ENTRY-ONLY
 1527|               (`cur != "SWEEP"`), so SWEEP.when IS still evaluated while the
 1528|               resolver is dwelling in SWEEP; and
 1529|           (2) every feature named by SWEEP.when also appears in RANGE.when,
 1530|               which is never skipped and is additionally read by
 1531|               _check_resolution.
 1532|         Making the set vary with a threshold would itself be a silent-gap
 1533|         generator -- the input contract must be readable off the config shape.
 1534|         """
 1535|         required: set[str] = set()
 1536|         for state_def in self._config["states"]:
 1537|             required.update((state_def.get("when") or {}).keys())
 1538|         return frozenset(required)

### features.crt_state_resolver:CRTStateResolver._index_when_features  (src/features/crt_state_resolver.py:1540-1549)
 1540|     def _index_when_features(self) -> dict[str, tuple[str, ...]]:
 1541|         """feature -> the CRT states whose `when:` names it (post-filter).
 1542| 
 1543|         Used only to make the supply error say WHY a feature is required.
 1544|         """
 1545|         idx: dict[str, list[str]] = {}
 1546|         for state_def in self._config["states"]:
 1547|             for fname in (state_def.get("when") or {}):
 1548|                 idx.setdefault(fname, []).append(state_def["name"])
 1549|         return {k: tuple(v) for k, v in idx.items()}

### features.crt_state_resolver:CRTStateResolver._resolve_waivers  (src/features/crt_state_resolver.py:1551-1574)
 1551|     def _resolve_waivers(self, waived: Iterable[str] | None) -> frozenset[str]:
 1552|         """Validate and freeze the missing-feature waiver set.
 1553| 
 1554|         A NAME LIST, never a `strict=False` boolean: a boolean waives an
 1555|         unbounded, unnamed set and stops tracking reality the moment the config
 1556|         grows a new `when:` name -- the same defect class this check closes.
 1557| 
 1558|         SELF-VALIDATING: the waived set must be a subset of what is actually
 1559|         required for THIS variant. So a waiver naming a feature that stops being
 1560|         `when:`-named goes red at construction rather than lingering as dead
 1561|         weight (the stale-allowance ratchet, applied at construction time).
 1562|         """
 1563|         if not waived:
 1564|             return frozenset()
 1565|         requested = {str(x).strip() for x in waived}
 1566|         stale = sorted(requested - self._required_when_features)
 1567|         if stale:
 1568|             raise ConfigLoadError(
 1569|                 f"allow_missing_when_features names {stale}, which are not "
 1570|                 f"`when:`-named for this variant (required: "
 1571|                 f"{sorted(self._required_when_features)}). Remove the stale "
 1572|                 "waiver rather than carrying it."
 1573|             )
 1574|         return frozenset(requested)

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.spec[3]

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


============================== PACKET A-0155 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0155 (tier A) - root features.crt_state_resolver:CRTStateResolver.resolve_batch
- Intended behaviour (spec):
  [features] (authority: CLAUDE.md 4 (no lookahead; schema hash is load-bearing), F-029, F-051, F-061, F-107, F-118)
  - Features must be point-in-time (no future bars); centered swings are known non-PIT (F-051).
  - Canonical vector order/length is pinned by the schema hash; a change requires re-baselining.
  - `atr` is close-relative; price-unit ATR is atr*close. Names must match their values (F-107).
  - Pattern/geometry quantities have ONE producer (candle_math / derived_math); local re-derivations are defects (F-046, F-047).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): CRTStateResolver._missing_supply_message -> CRTStateResolver._advance_htf [i] -> CRTStateResolver._apply_lifecycle_resets [i] -> CRTStateResolver._force_range_reset -> CRTStateResolver._check_session_gap -> CRTStateResolver._publish_resolution_evidence [i] -> CRTStateResolver._setup_reset_applies [i] -> CRTStateResolver._setup_reset_hit [i]
- Called from: features.crt_state_resolver:CRTStateResolver.resolve, features.crt_state_resolver:CRTStateResolver.resolve_metadata
KNOWN (already recorded - do NOT re-report these):
- F-069: CRTStateResolver cannot reach engine parity through configuration alone — EXPANSION entry uses a structurally different construction, not a 
- F-071: The committed repository was not the running system — 239 of 476 `src/` modules (50.2%), the entire Semantic OS, all CI, and the pre-commit 
- F-074: DISPLACEMENT is now a directional impulse away from the swept side — unsigned energy is no longer a legal SWEEP→DISPLACEMENT

CODE (only these functions are under review; STUBS are context only)
### features.crt_state_resolver:CRTStateResolver._missing_supply_message  (src/features/crt_state_resolver.py:1576-1592)
 1576|     def _missing_supply_message(self, missing: set[str]) -> str:
 1577|         """Explain WHICH feature is missing, WHY it is required, and WHO emits it."""
 1578|         lines = [
 1579|             "resolve(): missing required `when:`-named feature(s): "
 1580|             f"{sorted(missing)}"
 1581|         ]
 1582|         for name in sorted(missing):
 1583|             states = ", ".join(self._when_feature_states.get(name, ())) or "unknown"
 1584|             producer = _NON_VECTOR_PRODUCERS.get(name, "vector-bound canonical feature")
 1585|             lines.append(f"  - {name}: required by [{states}]; produced by {producer}")
 1586|         lines.append(
 1587|             "  These are NOT defaulted: a silent 0.0 would make the predicate "
 1588|             "fail exactly as a missing key did, which is the ambiguity this "
 1589|             "check removes. Supply them, or name them explicitly in "
 1590|             "`allow_missing_when_features`."
 1591|         )
 1592|         return "\n".join(lines)

### features.crt_state_resolver:CRTStateResolver._advance_htf  (src/features/crt_state_resolver.py:1190-1220)
 1190|     def _advance_htf(self, htf_id: Optional[str]) -> str:
 1191|         """Advance current HTF id (``active_htf_id``). Returns the new id.
 1192| 
 1193|         Does **not** decide RESET — that compares ``active_htf_id`` to frozen
 1194|         ``range_htf_id`` in ``_apply_lifecycle_resets`` (engine
 1195|         ``active_range.htf_candle_id`` semantics).
 1196| 
 1197|         Internal mode mirrors HTFBuilder: after every ``htf_candles_per_range``
 1198|         bars the window id advances (``HTF-{n:06d}``).
 1199|         """
 1200|         if htf_id is not None:
 1201|             new_id = str(htf_id)
 1202|             self._memory.active_htf_id = new_id
 1203|             return new_id
 1204| 
 1205|         if not self._lifecycle["htf_reset_enabled"]:
 1206|             return self._memory.active_htf_id
 1207| 
 1208|         n = self._lifecycle["htf_candles_per_range"]
 1209|         if n <= 0:
 1210|             return self._memory.active_htf_id
 1211|         self._memory.htf_bars_in_window += 1
 1212|         if self._memory.htf_bars_in_window < n:
 1213|             if not self._memory.active_htf_id:
 1214|                 self._memory.active_htf_id = "HTF-INIT"
 1215|             return self._memory.active_htf_id
 1216|         completed = max(1, self._memory.candle_index // n)
 1217|         new_id = f"HTF-{completed:06d}"
 1218|         self._memory.htf_bars_in_window = 0
 1219|         self._memory.active_htf_id = new_id
 1220|         return new_id

### features.crt_state_resolver:CRTStateResolver._apply_lifecycle_resets  (src/features/crt_state_resolver.py:1113-1171)
 1113|     def _apply_lifecycle_resets(
 1114|         self,
 1115|         *,
 1116|         timestamp: Optional[Any],
 1117|         force_reset: bool,
 1118|         reset_reason: Optional[str],
 1119|     ) -> tuple[bool, str, str]:
 1120|         """Apply forced / gap / HTF resets. Returns (did_reset, reason, kind).
 1121| 
 1122|         Priority (engine-aligned): force_reset ≥ gap ≥ HTF.
 1123| 
 1124|         HTF reset uses engine ResetLogic rule:
 1125|           current_htf_id != active_range.htf_candle_id  (``range_htf_id`` here)
 1126|         not "HTF id advanced on this bar only". Protected states suppress the
 1127|         reset but leave ``range_htf_id`` stale so the first unprotected bar
 1128|         still rebuilds (engine process_candle path).
 1129|         """
 1130|         # 1) Explicit force (event replay / external signal)
 1131|         if force_reset:
 1132|             reason = reset_reason or "force_reset"
 1133|             # Engine HTF resets create shadow from DISPLACEMENT; research
 1134|             # engine_reset injection must use kind=htf when reason says HTF so
 1135|             # pending_displacement_dir is set (B1d — 42/60 EXP entries are shadow).
 1136|             kind = "htf" if "HTF" in (reason or "") or "htf" in (reason or "").lower() else "forced"
 1137|             # Gap reasons stay non-htf even if forced
 1138|             if "gap" in (reason or "").lower() or "session gap" in (reason or "").lower():
 1139|                 kind = "gap"
 1140|             self._force_range_reset(reason, kind=kind)
 1141|             return True, reason, kind
 1142| 
 1143|         # 2) Session gap (always terminates narrative, including EXPANSION)
 1144|         # Backtest gap path: reset_to_range WITHOUT active_range rebuild.
 1145|         if self._lifecycle["gap_reset_enabled"] and timestamp is not None:
 1146|             gap_hit, gap_reason = self._check_session_gap(timestamp)
 1147|             if gap_hit:
 1148|                 self._force_range_reset(gap_reason, kind="gap")
 1149|                 return True, gap_reason, "gap"
 1150| 
 1151|         # 3) HTF id vs frozen range id (engine should_reset HTF branch)
 1152|         if self._lifecycle["htf_reset_enabled"] and self._memory.range_ready:
 1153|             cur_htf = self._memory.active_htf_id
 1154|             rng_htf = self._memory.range_htf_id
 1155|             if cur_htf and rng_htf and cur_htf != rng_htf:
 1156|                 cur = self._memory.current_state
 1157|                 protect = set(self._lifecycle["htf_protect_states"])
 1158|                 if self._lifecycle["htf_protect_execution"]:
 1159|                     protect.add("EXECUTION")
 1160|                 if cur in protect:
 1161|                     # Engine: DO NOT INTERRUPT ACTIVE SETUP — range_htf_id stays
 1162|                     logger.debug(
 1163|                         "HTF change suppressed (protected state=%s): range=%s current=%s",
 1164|                         cur, rng_htf, cur_htf,
 1165|                     )
 1166|                     return False, "", ""
 1167|                 reason = f"HTF changed: {rng_htf} → {cur_htf}"
 1168|                 self._force_range_reset(reason, kind="htf")
 1169|                 return True, reason, "htf"
 1170| 
 1171|         return False, "", ""

### features.crt_state_resolver:CRTStateResolver._force_range_reset  (src/features/crt_state_resolver.py:1222-1292)
 1222|     def _force_range_reset(self, reason: str, *, kind: str) -> None:
 1223|         """RESET → RANGE, clearing sticky narrative memory (engine reset_to_range)."""
 1224|         prev = self._memory.current_state
 1225|         # Shadow memory: HTF reset from DISPLACEMENT creates pending displacement
 1226|         if (
 1227|             kind == "htf"
 1228|             and prev == "DISPLACEMENT"
 1229|             and self._lifecycle["shadow_on_htf_displacement_reset"]
 1230|         ):
 1231|             self._memory.pending_displacement_active = True
 1232|             self._memory.pending_displacement_formed_idx = (
 1233|                 self._memory.displacement_candle_index
 1234|             )
 1235|             self._memory.pending_displacement_ttl = int(
 1236|                 self._lifecycle["pending_displacement_ttl_candles"]
 1237|             )
 1238|             # Engine: pending_displacement_dir = state.direction at HTF reset
 1239|             d = self._memory.displacement_direction
 1240|             self._memory.pending_displacement_dir = (
 1241|                 "LONG" if d > 0 else ("SHORT" if d < 0 else "NONE")
 1242|             )
 1243|             # Engine: pending_displacement_candle = state.displacement_candle (:1931)
 1244|             self._memory.pending_displacement_range = self._memory.displacement_candle_range
 1245|             # The engine keeps the whole candle; the retrace / extension rule needs its body.
 1246|             self._memory.pending_displacement_open = self._memory.displacement_candle_open
 1247|             self._memory.pending_displacement_close = (
 1248|                 self._memory.displacement_candle_close
 1249|                 if self._memory.displacement_candle_open is not None else None
 1250|             )
 1251|             # Engine skips TTL countdown on the creating bar (fall-through same candle)
 1252|             self._memory.pending_displacement_created_idx = self._memory.candle_index
 1253|         elif kind in ("gap", "forced", "setup"):
 1254|             # Non-HTF reset (gap, forced, retrace / extension) expires shadow (engine behaviour)
 1255|             self._memory.pending_displacement_active = False
 1256|             self._memory.pending_displacement_ttl = 0
 1257|             self._memory.pending_displacement_formed_idx = -1
 1258|             self._memory.pending_displacement_dir = "NONE"
 1259|             self._memory.pending_displacement_range = 0.0
 1260|             self._memory.pending_displacement_created_idx = -1
 1261|             self._memory.pending_displacement_open = None
 1262|             self._memory.pending_displacement_close = None
 1263| 
 1264|         if prev != "RANGE":
 1265|             self._transition_count += 1
 1266| 
 1267|         self._memory.current_state = "RANGE"
 1268|         self._memory.sweep_candle_index = -1
 1269|         self._memory.pending_sweep_candle_index = -1
 1270|         self._memory.pending_sweep_price = None
 1271|         self._memory.sweep_price = None
 1272|         self._memory.displacement_candle_index = -1
 1273|         self._memory.displacement_candle_open = None
 1274|         self._memory.displacement_candle_close = 0.0
 1275|         self._memory.displacement_candle_range = 0.0
 1276|         self._memory.displacement_direction = 0
 1277|         self._memory.retest_candle_index = -1
 1278|         self._memory.expansion_entry_index = -1
 1279|         self._memory.expansion_entry_ts = None
 1280|         self._memory.trade_active = False
 1281|         self._memory.last_reset_reason = reason
 1282| 
 1283|         if kind == "htf":
 1284|             self._memory.htf_reset_count += 1
 1285|         elif kind == "gap":
 1286|             self._memory.gap_reset_count += 1
 1287|         elif kind == "setup":
 1288|             self._memory.setup_reset_count += 1
 1289|         else:
 1290|             self._memory.forced_reset_count += 1
 1291| 
 1292|         logger.debug("RESET → RANGE | %s (was %s)", reason, prev)

### features.crt_state_resolver:CRTStateResolver._check_session_gap  (src/features/crt_state_resolver.py:1173-1188)
 1173|     def _check_session_gap(self, timestamp: Any) -> tuple[bool, str]:
 1174|         """GapDetector-equivalent: gap_mins > gap_reset_minutes → reset."""
 1175|         last = self._memory.last_timestamp
 1176|         if last is None:
 1177|             return False, ""
 1178|         try:
 1179|             delta = timestamp - last
 1180|             gap_mins = delta.total_seconds() / 60.0
 1181|         except (TypeError, AttributeError):
 1182|             return False, ""
 1183|         thr = self._lifecycle["gap_reset_minutes"]
 1184|         if gap_mins > thr:
 1185|             return True, (
 1186|                 f"Session gap detected: {gap_mins:.0f}min > {thr:.0f}min"
 1187|             )
 1188|         return False, ""

### features.crt_state_resolver:CRTStateResolver._publish_resolution_evidence  (src/features/crt_state_resolver.py:1937-1972)
 1937|     def _publish_resolution_evidence(
 1938|         self, *, funnel_state: str, validity_state: str, final_state: str
 1939|     ) -> None:
 1940|         """Copy this bar's decision provenance into ``last_resolver_evidence``.
 1941| 
 1942|         `resolution_site` is the DECIDING stage, precedence
 1943|         ``injection > validity > funnel`` — because stages 3 and 4 OVERWRITE the
 1944|         funnel's answer, so attributing an overwritten bar to its funnel site
 1945|         would be confidently wrong. Both intermediate states are published too,
 1946|         so the analysis side can see the rewrite rather than infer it.
 1947| 
 1948|         No-op unless ``record_resolver_evidence`` is on. The SITES themselves are
 1949|         recorded unconditionally by the branches; only this publish is gated.
 1950|         """
 1951|         if not self.record_resolver_evidence or self.last_resolver_evidence is None:
 1952|             return
 1953|         validity_rewrote = validity_state != funnel_state
 1954|         injection_applied = final_state != validity_state
 1955|         if injection_applied:
 1956|             # An injection that changed the answer but named no site is a real
 1957|             # gap, not a zero — say so rather than silently crediting the funnel.
 1958|             site = self._last_injection_site or "engine_injection_unattributed"
 1959|         elif validity_rewrote:
 1960|             site = "transition_validity_rewrite"
 1961|         else:
 1962|             site = self._last_funnel_site
 1963|         self.last_resolver_evidence.update({
 1964|             "funnel_site": self._last_funnel_site,
 1965|             "funnel_state": funnel_state,
 1966|             "validity_state": validity_state,
 1967|             "validity_rewrote": validity_rewrote,
 1968|             "injection_state": final_state,
 1969|             "injection_applied": injection_applied,
 1970|             "resolution_site": site,
 1971|             "pre_predicate": site in _PRE_PREDICATE_SITES,
 1972|         })

### features.crt_state_resolver:CRTStateResolver._setup_reset_hit  (src/features/crt_state_resolver.py:1300-1317)
 1300|     def _setup_reset_hit(self, raw: Mapping[str, float]) -> tuple[bool, str]:
 1301|         """The engine's retrace / extension rule on this bar's close (reset_geometry)."""
 1302|         from config_layer.reset_geometry import evaluate_retrace_extension
 1303| 
 1304|         close = raw.get("close")
 1305|         if close is None:
 1306|             return False, ""
 1307|         mem = self._memory
 1308|         return evaluate_retrace_extension(
 1309|             direction=mem.displacement_direction,
 1310|             close=float(close),
 1311|             disp_open=mem.displacement_candle_open,
 1312|             disp_close=(mem.displacement_candle_close
 1313|                         if mem.displacement_candle_open is not None else None),
 1314|             sweep_price=mem.sweep_price,
 1315|             retrace_reset_pct=float(self._crt_config.retrace_reset_pct),
 1316|             extension_reset_fib=float(self._crt_config.extension_reset_fib),
 1317|         )
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.reset_geometry:evaluate_retrace_extension  src/config_layer/reset_geometry.py:25  `def evaluate_retrace_extension(`  - Return ``(reset, reason)``. ``direction``: +1 LONG, -1 SHORT, 0 NONE.
TRIVIAL (omitted, <= 4 lines): CRTStateResolver._setup_reset_applies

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


============================== PACKET A-0156 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0156 (tier A) - root features.crt_state_resolver:CRTStateResolver.resolve_batch
- Intended behaviour (spec):
  [features] (authority: CLAUDE.md 4 (no lookahead; schema hash is load-bearing), F-029, F-051, F-061, F-107, F-118)
  - Features must be point-in-time (no future bars); centered swings are known non-PIT (F-051).
  - Canonical vector order/length is pinned by the schema hash; a change requires re-baselining.
  - `atr` is close-relative; price-unit ATR is atr*close. Names must match their values (F-107).
  - Pattern/geometry quantities have ONE producer (candle_math / derived_math); local re-derivations are defects (F-046, F-047).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): CRTStateResolver._predicates_match -> CRTStateResolver._sticky_age_expired -> CRTStateResolver._detect_htf_range_sweep [i] -> CRTStateResolver._sweep_entry_allowed -> CRTStateResolver._shadow_dir_matches [i] -> CRTStateResolver._displacement_entry_allowed -> CRTStateResolver._expansion_entry_allowed -> CRTStateResolver._continuous_gates_pass [i]
- Called from: features.crt_state_resolver:CRTStateResolver._apply_transition_validity, features.crt_state_resolver:CRTStateResolver._check_resolution, features.crt_state_resolver:CRTStateResolver._resolve_from_features, features.crt_state_resolver:CRTStateResolver._update_memory, features.crt_state_resolver:CRTStateResolver.resolve_metadata
KNOWN (already recorded - do NOT re-report these):
- F-069: CRTStateResolver cannot reach engine parity through configuration alone — EXPANSION entry uses a structurally different construction, not a 
- F-071: The committed repository was not the running system — 239 of 476 `src/` modules (50.2%), the entire Semantic OS, all CI, and the pre-commit 
- F-074: DISPLACEMENT is now a directional impulse away from the swept side — unsigned energy is no longer a legal SWEEP→DISPLACEMENT

CODE (only these functions are under review; STUBS are context only)
### features.crt_state_resolver:CRTStateResolver._predicates_match  (src/features/crt_state_resolver.py:2194-2212)
 2194|     def _predicates_match(
 2195|         self,
 2196|         when: dict[str, list[str]],
 2197|         feature_states: dict[str, str],
 2198|     ) -> bool:
 2199|         """Check if all predicates in ``when`` match.
 2200| 
 2201|         AND across features: EVERY feature's state must be in its allowed list.
 2202|         OR within a feature: ANY of the listed states satisfies.
 2203|         """
 2204|         if not when:
 2205|             return True  # empty predicates always match
 2206|         for fname, allowed_states in when.items():
 2207|             actual = feature_states.get(fname)
 2208|             if actual is None:
 2209|                 return False  # feature not available — predicate fails
 2210|             if actual not in allowed_states:
 2211|                 return False
 2212|         return True

### features.crt_state_resolver:CRTStateResolver._sticky_age_expired  (src/features/crt_state_resolver.py:2268-2305)
 2268|     def _sticky_age_expired(self, state: str) -> bool:
 2269|         """Return True if the sticky state's age window has been exceeded."""
 2270|         thr = self._config.get("thresholds", {})
 2271|         idx = self._memory.candle_index
 2272| 
 2273|         if state == "SWEEP":
 2274|             # Engine: age > max_sweep_age_candles (strict greater-than)
 2275|             max_age = int(thr["max_sweep_age_candles"])
 2276|             if self._memory.sweep_candle_index < 0:
 2277|                 return True
 2278|             return (idx - self._memory.sweep_candle_index) > max_age
 2279| 
 2280|         if state == "DISPLACEMENT":
 2281|             # B1e: engine has NO sticky age kill on DISPLACEMENT — only HTF reset
 2282|             # or successful →EXPANSION. A short max_displacement_age was forcing
 2283|             # RANGE before expansion gates could pass (7 fully-missed eng EXP eps).
 2284|             return False
 2285| 
 2286|         if state == "EXPANSION":
 2287|             return self._check_expired(self._memory.expansion_entry_ts)
 2288| 
 2289|         if state == "RETEST":
 2290|             # Soft-confirm window: soft_conf_max_candles (default 3)
 2291|             max_age = int(thr["soft_conf_max_candles"])
 2292|             if self._memory.retest_candle_index < 0:
 2293|                 return True
 2294|             return (idx - self._memory.retest_candle_index) >= max_age
 2295| 
 2296|         if state == "EXECUTION":
 2297|             # Without full trade lifecycle, cap EXECUTION at soft-confirm window
 2298|             max_age = int(thr["soft_conf_max_candles"])
 2299|             # Use retest index as proxy entry if no dedicated execution index
 2300|             entry = self._memory.retest_candle_index
 2301|             if entry < 0:
 2302|                 return True
 2303|             return (idx - entry) >= max_age
 2304| 
 2305|         return True

### features.crt_state_resolver:CRTStateResolver._detect_htf_range_sweep  (src/features/crt_state_resolver.py:1974-1996)
 1974|     def _detect_htf_range_sweep(self, raw: Mapping[str, float]) -> int:
 1975|         """Engine RangeDetector.detect_sweep geometry.
 1976| 
 1977|         Returns +1 (sell-side / high sweep → SHORT), -1 (buy-side / low → LONG),
 1978|         or 0. Engine uses strict close inequalities: close < h_ref / close > l_ref.
 1979|         """
 1980|         if not self._memory.range_ready:
 1981|             return 0
 1982|         h = raw.get("high")
 1983|         l = raw.get("low")
 1984|         c = raw.get("close")
 1985|         if h is None or l is None or c is None:
 1986|             return 0
 1987|         h_ref = self._memory.range_h_ref
 1988|         l_ref = self._memory.range_l_ref
 1989|         swept_high = _swept_high(float(h), float(c), h_ref)
 1990|         swept_low = _swept_low(float(l), float(c), l_ref)
 1991|         if not swept_high and not swept_low:
 1992|             return 0
 1993|         # Engine: if both (rare), direction = SHORT if swept_high else LONG
 1994|         if swept_high:
 1995|             return 1
 1996|         return -1

### features.crt_state_resolver:CRTStateResolver._sweep_entry_allowed  (src/features/crt_state_resolver.py:1880-1895)
 1880|     def _sweep_entry_allowed(self, raw: Mapping[str, float]) -> bool:
 1881|         """Engine-grade SWEEP entry funnel (try_range_to_sweep).
 1882| 
 1883|         * Already in SWEEP → allow (sticky re-eval; age expiry handled earlier)
 1884|         * From RANGE → allow (founding event; detector is sweep_geometry)
 1885|         * From SHADOW_PENDING → allow (shadow collapse step to SWEEP)
 1886|         * Else → reject (cannot jump into SWEEP mid-funnel)
 1887| 
 1888|         Detector geometry (B1): ``htf_range`` uses engine HTF active-range
 1889|         cross-and-close-back; ``pipeline_swing`` uses FeaturePipeline
 1890|         liquidity_sweep when-block (legacy).
 1891|         """
 1892|         cur = self._memory.current_state
 1893|         if cur in ("SWEEP", "RANGE", "SHADOW_PENDING"):
 1894|             return True
 1895|         return False

### features.crt_state_resolver:CRTStateResolver._shadow_dir_matches  (src/features/crt_state_resolver.py:1998-2006)
 1998|     def _shadow_dir_matches(self, sweep_sig: int) -> bool:
 1999|         """Engine: confirming sweep.direction == pending_displacement_dir."""
 2000|         pending = self._memory.pending_displacement_dir
 2001|         if pending in ("", "NONE") or sweep_sig == 0:
 2002|             # Unknown pending dir: allow resume (fail-open on incomplete memory)
 2003|             return True
 2004|         # sweep_sig +1 = sell-side = SHORT; -1 = buy-side = LONG
 2005|         want = "SHORT" if sweep_sig > 0 else "LONG"
 2006|         return pending == want

### features.crt_state_resolver:CRTStateResolver._displacement_entry_allowed  (src/features/crt_state_resolver.py:2008-2080)
 2008|     def _displacement_entry_allowed(self, raw: Mapping[str, float]) -> bool:
 2009|         """Engine-grade DISPLACEMENT entry (try_sweep_to_displacement).
 2010| 
 2011|         ONLY from SWEEP. Gates (all must pass):
 2012|           0. directional contract (CH-directional-displacement-contract):
 2013|              LONG  → close > open; SHORT → close < open
 2014|           1. sweep age <= max_sweep_age_candles
 2015|           2. abs(close-open) >= atr_min_displacement * atr_abs
 2016|           3. body_ratio >= body_ratio_min
 2017|           4. candle_range (v4.0; ≡ engine wick_size) >= atr_multiplier_min * atr_abs
 2018|         """
 2019|         thr = self._config.get("thresholds", {})
 2020|         cur = self._memory.current_state
 2021| 
 2022|         if cur == "DISPLACEMENT":
 2023|             return True  # sticky dwell
 2024| 
 2025|         if cur != "SWEEP":
 2026|             return False
 2027| 
 2028|         # Stale sweep — do not promote (engine expires sweep → RANGE path)
 2029|         if self._sticky_age_expired("SWEEP"):
 2030|             return False
 2031| 
 2032|         close = raw.get("close")
 2033|         open_ = raw.get("open")
 2034|         if close is None or open_ is None:
 2035|             return False
 2036| 
 2037|         # Gate 0 — directional impulse. Sweep side is stored at SWEEP entry as
 2038|         # displacement_direction (+1 LONG / -1 SHORT). Fail-closed if unknown.
 2039|         want = int(self._memory.displacement_direction or 0)
 2040|         if want == 0:
 2041|             return False
 2042|         if want > 0 and not (float(close) > float(open_)):
 2043|             return False
 2044|         if want < 0 and not (float(close) < float(open_)):
 2045|             return False
 2046| 
 2047|         atr_abs = self._atr_abs(raw)
 2048|         if atr_abs is None or atr_abs <= 0:
 2049|             return False
 2050| 
 2051|         # (2) min body move in price units
 2052|         move = abs(float(close) - float(open_))
 2053|         min_move = float(thr["atr_min_displacement"]) * atr_abs
 2054|         if move < min_move:
 2055|             return False
 2056| 
 2057|         # (3) body_ratio
 2058|         body = raw.get("body_ratio")
 2059|         body_min = float(thr["body_ratio_min"])
 2060|         if body is not None and float(body) < body_min:
 2061|             return False
 2062| 
 2063|         # (4) candle_range vs ATR — engine try_sweep_to_displacement gate 4
 2064|         # (crt_engine_v2.py:1198 → candle.wick_size < atr_multiplier_min * atr_abs, where the
 2065|         # engine's Candle.wick_size ≡ FM-002 candle_range = high - low).
 2066|         # SCHEMA v4.0 renamed the canonical column `wick_size` → `candle_range`
 2067|         # (feature_schema.py:89): the canonical vector no longer carries `wick_size`, so the prior
 2068|         # `raw.get("wick_size")` was always None and this gate silently no-op'd on every real
 2069|         # vector — the shadow was looser than the engine here. feature_pipeline emits candle_range
 2070|         # ABSOLUTE (high - low, un-normalized), the same units as atr_abs, so the comparison is
 2071|         # direct (no relative/absolute guess). `wick_size` is kept only as a read-side fallback for
 2072|         # pre-v4 / synthetic dicts. Present on the canonical path ⇒ fail-closed like the engine;
 2073|         # genuinely absent (partial synthetic vector) ⇒ skip.
 2074|         candle_range = raw.get("candle_range", raw.get("wick_size"))
 2075|         if candle_range is not None:
 2076|             wick_min = float(thr["atr_multiplier_min"]) * atr_abs
 2077|             if float(candle_range) < wick_min:
 2078|                 return False
 2079| 
 2080|         return True

### features.crt_state_resolver:CRTStateResolver._expansion_entry_allowed  (src/features/crt_state_resolver.py:2082-2129)
 2082|     def _expansion_entry_allowed(self, raw: Mapping[str, float]) -> bool:
 2083|         """Engine-grade EXPANSION entry (try_displacement_to_expansion + shadow).
 2084| 
 2085|         Funnel (hard):
 2086|           * already in EXPANSION → allow (sticky re-evaluation / dwell)
 2087|           * from DISPLACEMENT → require ATR-distance extension past disp_close
 2088|           * from SWEEP / SHADOW_PENDING with pending_displacement_active →
 2089|             shadow resume (engine skips strength check)
 2090|           * otherwise → reject (engine never enters EXPANSION from RANGE)
 2091| 
 2092|         Continuous (DISPLACEMENT path only):
 2093|           * directional extension of close beyond displacement_candle_close
 2094|           * abs(close - disp_close) >= expansion_atr_min_distance * atr_abs
 2095|         """
 2096|         thr = self._config.get("thresholds", {})
 2097|         cur = self._memory.current_state
 2098| 
 2099|         if cur == "EXPANSION":
 2100|             return True  # dwell; lifecycle/TTL owns exit
 2101| 
 2102|         # Shadow resume: SHADOW_PENDING→SWEEP→EXPANSION collapse (43/60 engine entries)
 2103|         if cur in ("SWEEP", "SHADOW_PENDING") and self._memory.pending_displacement_active:
 2104|             return True
 2105| 
 2106|         if cur != "DISPLACEMENT":
 2107|             return False
 2108| 
 2109|         # ── DISPLACEMENT → EXPANSION: the engine's own rule (2026-10-16) ─────────────
 2110|         # config_layer.expansion_geometry is what StateMachine.try_displacement_to_expansion
 2111|         # calls; this used to be a near-copy. The bar's OHLC is required (no bar, no test).
 2112|         # Declared difference that remains: atr_abs is the vector's atr x close, not the
 2113|         # engine's own SMA-of-true-range state.atr_abs (same note as the reused RETEST rule).
 2114|         from config_layer.expansion_geometry import evaluate_displacement_to_expansion
 2115| 
 2116|         close, o = raw.get("close"), raw.get("open")
 2117|         if close is None or o is None:
 2118|             return False
 2119|         mem = self._memory
 2120|         geo = evaluate_displacement_to_expansion(
 2121|             direction=mem.displacement_direction,
 2122|             open_=float(o), close=float(close),
 2123|             # displacement_candle_close 0.0 is the memory's "unknown" (reset) value.
 2124|             disp_close=(mem.displacement_candle_close
 2125|                         if mem.displacement_candle_close > 0 else None),
 2126|             atr_abs=self._atr_abs(raw) or 0.0,
 2127|             expansion_atr_min_distance=float(thr["expansion_atr_min_distance"]),
 2128|         )
 2129|         return geo.passed

### features.crt_state_resolver:CRTStateResolver._continuous_gates_pass  (src/features/crt_state_resolver.py:1833-1878)
 1833|     def _continuous_gates_pass(self, state_name: str, raw: Mapping[str, float]) -> bool:
 1834|         """Apply continuous thresholds from config for selected states.
 1835| 
 1836|         Discrete feature states alone over-fire RETEST/EXECUTION because the
 1837|         pipeline ``retest_flag`` is a rolling-lookback OR of any recent sweep
 1838|         near EMA — far looser than the CRT engine's EXPANSION→RETEST gate.
 1839|         When raw continuous values are present, apply the declared thresholds.
 1840|         Missing values → pass (fail-open for synthetic / partial vectors).
 1841|         """
 1842|         thr = self._config.get("thresholds", {})
 1843| 
 1844|         if state_name == "SWEEP":
 1845|             return self._sweep_entry_allowed(raw)
 1846| 
 1847|         if state_name == "DISPLACEMENT":
 1848|             return self._displacement_entry_allowed(raw)
 1849| 
 1850|         if state_name == "EXPANSION":
 1851|             return self._expansion_entry_allowed(raw)
 1852| 
 1853|         if state_name in ("RETEST", "EXECUTION"):
 1854|             depth_max = float(thr["retest_depth_max"])
 1855|             depth = raw.get("retest_depth")
 1856|             if depth is not None and depth > depth_max:
 1857|                 return False
 1858|             # Must arrive via the funnel (not cold-start from RANGE)
 1859|             if state_name == "RETEST" and self._memory.current_state not in (
 1860|                 "EXPANSION", "RETEST"
 1861|             ):
 1862|                 return False
 1863|             if state_name == "EXECUTION" and self._memory.current_state not in (
 1864|                 "RETEST", "EXECUTION"
 1865|             ):
 1866|                 return False
 1867|             # EXECUTION also requires risk score when present (engine score_threshold).
 1868|             # Without a score feature the gate fails closed — EXECUTION is the
 1869|             # rarest state and must not fire on retest_flag alone.
 1870|             if state_name == "EXECUTION":
 1871|                 score = raw.get("score", raw.get("risk_score", raw.get("crt_structure_rule_score")))
 1872|                 score_thr = float(thr["score_threshold"])
 1873|                 if score is None:
 1874|                     return False  # fail closed: no score ⇒ no EXECUTION
 1875|                 if score < score_thr:
 1876|                     return False
 1877| 
 1878|         return True
STUBS (callees outside this flow - signature + first docstring line only)
- features.crt_state_resolver:CRTStateResolver._check_expired  src/features/crt_state_resolver.py:2423  `def _check_expired(self, timestamp: Optional[Any] = None) -> bool:`  - Check if the EXPANSION TTL has been exceeded.
- structure.predicates:swept_high  src/structure/predicates.py:71  `def swept_high(high: float, close: float, h_ref: float) -> bool:`  - Buy-side liquidity taken: traded ABOVE `h_ref` but closed back BELOW it.
- structure.predicates:swept_low  src/structure/predicates.py:83  `def swept_low(low: float, close: float, l_ref: float) -> bool:`  - Sell-side liquidity taken: traded BELOW `l_ref` but closed back ABOVE it.
- features.crt_state_resolver:CRTStateResolver._atr_abs  src/features/crt_state_resolver.py:2131  `def _atr_abs(self, raw: Mapping[str, float]) -> Optional[float]:`  - Resolve absolute ATR from the feature vector.
- config_layer.expansion_geometry:evaluate_displacement_to_expansion  src/config_layer/expansion_geometry.py:43  `def evaluate_displacement_to_expansion(`  - ``direction``: +1 LONG, -1 SHORT, 0 NONE. ``disp_close`` None = no displacement candle.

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


============================== PACKET A-0157 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0157 (tier A) - root features.crt_state_resolver:create_resolver
- Intended behaviour (spec):
  [config_layer] (authority: CLAUDE.md 4.0, 6.5)
  - ACTIVE_VERSION is the only runtime truth; a missing/unknown key must fail fast (RuntimeError / ValueError), never silently default.
  - Config reads use strict _require-style accessors; soft `.get(key, literal)` for new behavioural knobs is deprecated.
  [features] (authority: CLAUDE.md 4 (no lookahead; schema hash is load-bearing), F-029, F-051, F-061, F-107, F-118)
  - Features must be point-in-time (no future bars); centered swings are known non-PIT (F-051).
  - Canonical vector order/length is pinned by the schema hash; a change requires re-baselining.
  - `atr` is close-relative; price-unit ATR is atr*close. Names must match their values (F-107).
  - Pattern/geometry quantities have ONE producer (candle_math / derived_math); local re-derivations are defects (F-046, F-047).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): create_resolver -> CRTStateResolver.__init__ -> get_prod_config -> CRTStateResolver._load_config -> CRTStateResolver._reject_shared_yaml_literals -> FeatureStateEncoder.__init__ -> load_ontology -> CRTStateResolver._load_links_registry
- Called from: agent.modes.copilot_mode:_engine_run, agent.modes.copilot_mode:_fusion_explain, agent.modes.copilot_mode:_planner_plan, agent.modes.copilot_mode:_risk_check, agent.modes.pipeline_mode:_backtest_run
KNOWN (already recorded - do NOT re-report these):
- F-038: In the gate-ON fusion the "RR" engine is a GAUSSIAN DUPLICATE — rr_fusion degrades to gaussian on ~all candidate bars [FIX SHIPPED — rr_fusi
- F-066: MT5-sourced `session`/`hour_of_day` (FM-052) are derived from broker-server time labeled as UTC — 53.36% of XAUUSD bars carry the wrong sess
- F-069: CRTStateResolver cannot reach engine parity through configuration alone — EXPANSION entry uses a structurally different construction, not a 
- F-071: The committed repository was not the running system — 239 of 476 `src/` modules (50.2%), the entire Semantic OS, all CI, and the pre-commit 
- F-074: DISPLACEMENT is now a directional impulse away from the swept side — unsigned energy is no longer a legal SWEEP→DISPLACEMENT

CODE (only these functions are under review; STUBS are context only)
### features.crt_state_resolver:create_resolver  (src/features/crt_state_resolver.py:2521-2543)
 2521| def create_resolver(
 2522|     config_path: Optional[Path | str] = None,
 2523|     ontology_path: Optional[Path | str] = None,
 2524|     *,
 2525|     instrument: str | None = None,
 2526|     crt_config: object | None = None,
 2527| ) -> CRTStateResolver:
 2528|     """Create a configured CRTStateResolver with optional overrides.
 2529| 
 2530|     Pass exactly one of ``instrument`` or ``crt_config`` (same rule as
 2531|     CRTStateResolver).
 2532|     """
 2533|     ontology = None
 2534|     if ontology_path:
 2535|         import yaml as _yaml
 2536|         with open(ontology_path, "r", encoding="utf-8") as fh:
 2537|             ontology = _yaml.safe_load(fh)
 2538|     return CRTStateResolver(
 2539|         config_path=config_path,
 2540|         ontology=ontology,
 2541|         instrument=instrument,
 2542|         crt_config=crt_config,
 2543|     )

### features.crt_state_resolver:CRTStateResolver.__init__  (src/features/crt_state_resolver.py:399-493)
  399|     def __init__(
  400|         self,
  401|         config_path: Path | str | None = None,
  402|         ontology: dict | None = None,
  403|         *,
  404|         instrument: str | None = None,
  405|         crt_config: "CRTConfig | None" = None,
  406|         variant: str | None = None,
  407|         links: Iterable[str] | None = None,
  408|         links_config_path: Path | str | None = None,
  409|         allow_missing_when_features: Iterable[str] | None = None,
  410|     ):
  411|         if instrument is None and crt_config is None:
  412|             raise ConfigLoadError(
  413|                 "CRTStateResolver requires instrument= or crt_config=; neither was given"
  414|             )
  415|         if instrument is not None and crt_config is not None:
  416|             raise ConfigLoadError(
  417|                 "CRTStateResolver received both instrument= and crt_config=; "
  418|                 "pass exactly one"
  419|             )
  420|         if crt_config is None:
  421|             from config_layer.production_config import get_prod_config
  422|             crt_config = get_prod_config(str(instrument))
  423|             self._config_source = str(instrument)
  424|         else:
  425|             self._config_source = "caller-supplied"
  426|         self._crt_config = crt_config
  427|         self._config_version = _crt_config_version(crt_config)
  428|         self._config_path = Path(config_path) if config_path else _CRT_STATES_CONFIG
  429|         self._links_config_path = (
  430|             Path(links_config_path) if links_config_path else _LINKS_CONFIG
  431|         )
  432|         self._config = self._load_config()
  433|         self._reject_shared_yaml_literals()
  434|         self._install_crtconfig_thresholds()
  435|         self._encoder = FeatureStateEncoder(ontology or load_ontology())
  436|         # Registry loads BEFORE validation so a clause's `link:` id is checked
  437|         # against real links rather than accepted on faith.
  438|         self._links_registry = self._load_links_registry()
  439|         # Validation runs on the UNFILTERED config: every clause across every
  440|         # link, enabled or not. Otherwise a typo inside a disabled link's clause
  441|         # stays hidden until someone enables it -- the exact silent-gap class
  442|         # this program exists to close.
  443|         self._validate_predicates()
  444|         self._variant_id, self._enabled_links = self._resolve_enabled_links(variant, links)
  445|         # Filtering happens AFTER validation and rewrites each state's `when` in
  446|         # place, so every downstream reader (the state loop AND _check_resolution)
  447|         # sees the resolved variant without needing to know links exist.
  448|         self._apply_link_filter()
  449|         self._required_when_features = self._compute_required_when_features()
  450|         self._when_feature_states = self._index_when_features()
  451|         self._waived_when_features = self._resolve_waivers(allow_missing_when_features)
  452|         self._memory = CRTStateMemory()
  453|         self._counts: dict[str, int] = {}
  454|         self._transition_count: int = 0
  455|         self._lifecycle = self._load_lifecycle()
  456|         # EPIC-84 KEPT (this site and every other `self._config.get("thresholds",
  457|         # {})` in this file — 13 total, see _install_crtconfig_thresholds above,
  458|         # called at construction before any of them run): the outer "thresholds"
  459|         # key is GUARANTEED present via `self._config.setdefault("thresholds", {})`
  460|         # — this `{}` fallback is unreachable, not a live config gap. Individual
  461|         # threshold keys within `thr[...]` are already bare-indexed (raise if
  462|         # absent) everywhere except the two F-069-documented flags below and the
  463|         # nested "lifecycle" sub-block (itself also setdefault-guaranteed).
  464|         # B1: SWEEP detector geometry (research shadow only — not production engine)
  465|         thr0 = self._config.get("thresholds", {})
  466|         geom = str(thr0.get("sweep_geometry", "htf_range")).strip().lower()
  467|         if geom not in ("htf_range", "pipeline_swing"):
  468|             raise ConfigLoadError(
  469|                 f"thresholds.sweep_geometry must be 'htf_range' or 'pipeline_swing', got {geom!r}"
  470|             )
  471|         self._sweep_geometry = geom
  472|         # ── RC-003: additive, default-OFF evidence capture (OBSERVATION_ONLY).
  473|         # resolve() computes feature_states and (under htf_range) sweep_sig, then
  474|         # returns only the final state string -- the evidence that produced the
  475|         # answer is discarded. Downstream research had to reach into private
  476|         # methods from outside the class to see it. This records it instead.
  477|         # Reads already-computed local state; never influences control flow.
  478|         self.record_resolver_evidence: bool = False
  479|         self.last_resolver_evidence: dict | None = None
  480|         # CH-resolution-site: which branch produced the last answer. Written
  481|         # UNCONDITIONALLY (not gated on record_resolver_evidence) -- a branch that
  482|         # only runs when the flag is on is a branch the default path never
  483|         # exercises, so the flag would be testing different code than production.
  484|         # Only the PUBLISH into last_resolver_evidence is flag-gated.
  485|         self._last_funnel_site: str | None = None
  486|         self._last_injection_site: str | None = None
  487|         # Engine CRTConfig.atr_period — used to rebuild active_range on HTF/gap reset
  488|         # (crt_engine_v2.process_candle:2656-2658 uses candle_buffer[-atr_period:]).
  489|         self._range_atr_period = int(thr0["range_atr_period"])
  490|         if self._range_atr_period < 1:
  491|             raise ConfigLoadError("thresholds.range_atr_period must be >= 1")
  492|         # Cap OHLC buffer (engine uses atr_period * atr_buffer_multiplier; 14*3=42)
  493|         self._ohlc_buffer_cap = max(self._range_atr_period * 3, 48)

### config_layer.production_config:get_prod_config  (src/config_layer/production_config.py:272-297)
  272| def get_prod_config(instrument: str) -> CRTConfig:
  273|     """
  274|     Build the production CRTConfig for the given instrument.
  275| 
  276|     Loads params from the production registry (PROD_VERSION).
  277|     Verifies config hash before building — detects accidental edits.
  278|     Market router automatically applies FOREX or CRYPTO base profile.
  279| 
  280|     Parameters
  281|     ----------
  282|     instrument : str
  283|         Trading instrument (e.g. 'EURUSD', 'BTCUSDT').
  284| 
  285|     Returns
  286|     -------
  287|     CRTConfig
  288|         Frozen, immutable config. Ready for CRTEngine or BacktestRunner.
  289| 
  290|     Raises
  291|     ------
  292|     RuntimeError
  293|         If production registry file is missing (never run with defaults).
  294|     RuntimeError
  295|         If config_hash mismatch (file was tampered).
  296|     """
  297|     return load_prod_config_from_registry(PROD_VERSION, instrument)

### features.crt_state_resolver:CRTStateResolver._load_config  (src/features/crt_state_resolver.py:1344-1363)
 1344|     def _load_config(self) -> dict:
 1345|         """Load and validate the CRT states config YAML."""
 1346|         path = self._config_path
 1347|         if not path.exists():
 1348|             raise ConfigLoadError(f"CRT states config not found: {path}")
 1349|         try:
 1350|             with open(path, "r", encoding="utf-8") as fh:
 1351|                 cfg = yaml.safe_load(fh)
 1352|         except Exception as e:
 1353|             raise ConfigLoadError(f"Failed to parse {path}: {e}") from e
 1354| 
 1355|         required_keys = ["version", "states", "valid_transitions", "thresholds"]
 1356|         for key in required_keys:
 1357|             if key not in cfg:
 1358|                 raise ConfigLoadError(f"Config {path} missing required key: {key}")
 1359| 
 1360|         if not isinstance(cfg["states"], list) or len(cfg["states"]) == 0:
 1361|             raise ConfigLoadError(f"Config {path}: 'states' must be a non-empty list")
 1362| 
 1363|         return cfg

### features.crt_state_resolver:CRTStateResolver._reject_shared_yaml_literals  (src/features/crt_state_resolver.py:495-507)
  495|     def _reject_shared_yaml_literals(self) -> None:
  496|         """A shared key still sitting in the YAML is a second copy. Fail closed."""
  497|         thr = self._config.get("thresholds") or {}
  498|         life = thr.get("lifecycle") or {}
  499|         present = [k for k in SHARED_THRESHOLD_TO_CRT if k in thr]
  500|         present += [
  501|             f"lifecycle.{k}" for k in SHARED_LIFECYCLE_TO_CRT if isinstance(life, dict) and k in life
  502|         ]
  503|         if present:
  504|             raise ConfigLoadError(
  505|                 "market_crt_states.yaml thresholds still contain shared CRTConfig "
  506|                 f"keys {present}; delete the literals — the resolver reads CRTConfig"
  507|             )

### features.feature_states:FeatureStateEncoder.__init__  (src/features/feature_states.py:68-133)
   68|     def __init__(self, ontology: dict | None = None):
   69|         ont = ontology if ontology is not None else load_ontology()
   70| 
   71|         stateful: dict[str, StatefulFeature] = {}
   72|         for section in _ITERATED_SECTIONS:
   73|             for name, spec in (ont.get(section) or {}).items():
   74|                 states = spec.get("states")
   75|                 if not states:
   76|                     continue  # continuous / unbanded — declared empty, deliberately not encoded
   77|                 value_to_state: dict[int, str] = {}
   78|                 for st in states:
   79|                     # Fail at construction on malformed declarations — no lenient parsing.
   80|                     if "value" not in st or "name" not in st:
   81|                         raise ValueError(
   82|                             f"ontology {section}.{name}: states entry missing 'value'/'name': {st!r}"
   83|                         )
   84|                     value = st["value"]
   85|                     if not isinstance(value, int):
   86|                         raise ValueError(
   87|                             f"ontology {section}.{name}: state {st['name']!r} has non-integer "
   88|                             f"value {value!r} — enumerated domains are integer-valued"
   89|                         )
   90|                     if value in value_to_state:
   91|                         raise ValueError(
   92|                             f"ontology {section}.{name}: duplicate state value {value}"
   93|                         )
   94|                     value_to_state[value] = str(st["name"])
   95| 
   96|                 # EPIC-84 KEPT (both .get() below): safe navigation immediately
   97|                 # followed by a strict check — category is required and raises
   98|                 # if absent; a missing lineage.vector_key legitimately means
   99|                 # "non-vector stateful identity" (index=None below).
  100|                 category = (spec.get("taxonomy") or {}).get("category")
  101|                 if not isinstance(category, str) or not category:
  102|                     # Mandatory schema-wide (validate_registry enforces it too); a stateful
  103|                     # identity without a dimension cannot be placed in a Market Context.
  104|                     raise ValueError(
  105|                         f"ontology {section}.{name}: missing taxonomy.category "
  106|                         "(required — it is the Market Context dimension)"
  107|                     )
  108|                 vk = (spec.get("lineage") or {}).get("vector_key")
  109|                 index = FEATURE_INDEX_MAP[vk] if isinstance(vk, str) and vk else None
  110|                 stateful[name] = StatefulFeature(
  111|                     name=name,
  112|                     fm_id=str(spec["id"]),
  113|                     section=section,
  114|                     category=category,
  115|                     vector_index=index,
  116|                     value_to_state=value_to_state,
  117|                 )
  118| 
  119|         if not stateful:
  120|             raise ValueError("ontology declares no states — encoder has nothing to interpret")
  121| 
  122|         self._stateful = stateful
  123|         # Vector-bound subset, in canonical index order — the deterministic emission order.
  124|         self._vector_bound: tuple[StatefulFeature, ...] = tuple(sorted(
  125|             (sf for sf in stateful.values() if sf.vector_index is not None),
  126|             key=lambda sf: sf.vector_index,
  127|         ))
  128|         # Canonical features with NO declared states — the explicit "continuous / uninterpreted"
  129|         # remainder, exposed so coverage is checkable instead of implicit.
  130|         bound_names = {sf.name for sf in self._vector_bound}
  131|         self._continuous: tuple[str, ...] = tuple(
  132|             f for f in CANONICAL_FEATURES if f not in bound_names
  133|         )

### features.registry._loader:load_ontology  (src/features/registry/_loader.py:13-21)
   13| def load_ontology(path: Path | None = None) -> dict:
   14|     """Load and return the market ontology dict. Lazy PyYAML import."""
   15|     import yaml  # lazy — importing the registry never forces PyYAML onto the hot path
   16|     p = (path or _ONTOLOGY_PATH).resolve()
   17|     mtime_ns = p.stat().st_mtime_ns
   18|     cached = _CACHE.get(p)
   19|     if cached is None or cached[0] != mtime_ns:
   20|         _CACHE[p] = (mtime_ns, yaml.safe_load(p.read_text(encoding="utf-8")))
   21|     return copy.deepcopy(_CACHE[p][1])

### features.crt_state_resolver:CRTStateResolver._load_links_registry  (src/features/crt_state_resolver.py:1440-1458)
 1440|     def _load_links_registry(self) -> dict:
 1441|         """Load the link/variant registry. Absent file => no links declared.
 1442| 
 1443|         A missing registry is legitimate (the resolver predates links and every
 1444|         baseline clause is untagged), but a PRESENT-and-malformed one is not.
 1445|         """
 1446|         path = self._links_config_path
 1447|         if not path.exists():
 1448|             return {"links": {}, "variants": {}}
 1449|         try:
 1450|             with open(path, "r", encoding="utf-8") as fh:
 1451|                 reg = yaml.safe_load(fh) or {}
 1452|         except Exception as e:
 1453|             raise ConfigLoadError(f"Failed to parse {path}: {e}") from e
 1454|         if not isinstance(reg.get("links", {}), Mapping):
 1455|             raise ConfigLoadError(f"{path}: 'links' must be a mapping")
 1456|         if not isinstance(reg.get("variants", {}), Mapping):
 1457|             raise ConfigLoadError(f"{path}: 'variants' must be a mapping")
 1458|         return reg
STUBS (callees outside this flow - signature + first docstring line only)
- features.crt_state_resolver:_crt_config_version  src/features/crt_state_resolver.py:131  `def _crt_config_version(cfg: object) -> str | None:`  - Version stamped on the object, or on its provenance record when the
- features.crt_state_resolver:CRTStateResolver._install_crtconfig_thresholds  src/features/crt_state_resolver.py:509  `def _install_crtconfig_thresholds(self) -> None:`  - Copy CRTConfig fields into the resolver's existing threshold names.
- features.crt_state_resolver:CRTStateResolver._validate_predicates  src/features/crt_state_resolver.py:1365  `def _validate_predicates(self) -> None:`  - Validate that all predicate references match known feature states.
- features.crt_state_resolver:CRTStateResolver._resolve_enabled_links  src/features/crt_state_resolver.py:1460  `def _resolve_enabled_links(`  - Resolve (variant_id, enabled_links). Default is EVERY LINK OFF.
- features.crt_state_resolver:CRTStateResolver._apply_link_filter  src/features/crt_state_resolver.py:1500  `def _apply_link_filter(self) -> None:`  - Rewrite each state's `when` to the clauses active for this variant.
- features.crt_state_resolver:CRTStateResolver._compute_required_when_features  src/features/crt_state_resolver.py:1516  `def _compute_required_when_features(self) -> frozenset[str]:`  - Features every `resolve()` caller must supply, for THIS variant.
- features.crt_state_resolver:CRTStateResolver._index_when_features  src/features/crt_state_resolver.py:1540  `def _index_when_features(self) -> dict[str, tuple[str, ...]]:`  - feature -> the CRT states whose `when:` names it (post-filter).
- features.crt_state_resolver:CRTStateResolver._resolve_waivers  src/features/crt_state_resolver.py:1551  `def _resolve_waivers(self, waived: Iterable[str] | None) -> frozenset[str]:`  - Validate and freeze the missing-feature waiver set.
- features.crt_state_resolver:CRTStateResolver._load_lifecycle  src/features/crt_state_resolver.py:1085  `def _load_lifecycle(self) -> dict[str, Any]:`  - Load lifecycle block from thresholds. Boolean/minute defaults match the active backtest; the HTF window
- config_layer.production_config:load_prod_config_from_registry  src/config_layer/production_config.py:337  `def load_prod_config_from_registry(`  - Load a versioned config from the production registry and build a CRTConfig.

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


============================== PACKET A-0158 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0158 (tier A) - root features.dataset_builder:validate_features
- Intended behaviour (spec):
  [features] (authority: CLAUDE.md 4 (no lookahead; schema hash is load-bearing), F-029, F-051, F-061, F-107, F-118)
  - Features must be point-in-time (no future bars); centered swings are known non-PIT (F-051).
  - Canonical vector order/length is pinned by the schema hash; a change requires re-baselining.
  - `atr` is close-relative; price-unit ATR is atr*close. Names must match their values (F-107).
  - Pattern/geometry quantities have ONE producer (candle_math / derived_math); local re-derivations are defects (F-046, F-047).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): validate_features -> extract_bitnet_features [i] -> build_dataset [i] -> build_dataset_entry -> compute_feature_hash [i] -> rr_to_class [i]
- Called from: scripts.training.train_gaussian_xauusd:main, training.evaluator:evaluate_gaussian, training.trainer:cross_val_gaussian, training.trainer:train_gaussian

CODE (only these functions are under review; STUBS are context only)
### features.dataset_builder:validate_features  (src/features/dataset_builder.py:17-35)
   17| def validate_features(features: dict) -> bool:
   18|     """Validate that all required features are present and correctly typed."""
   19|     for key, expected_type in FEATURE_SCHEMA.items():
   20|         if key not in features:
   21|             raise ValueError(f"Missing feature: {key}")
   22|         value = features[key]
   23|         if expected_type == bool:
   24|             if not isinstance(value, bool):
   25|                 raise TypeError(f"Feature '{key}' expected bool, got {type(value).__name__}")
   26|         elif expected_type == float:
   27|             if not isinstance(value, (int, float)):
   28|                 raise TypeError(f"Feature '{key}' expected float, got {type(value).__name__}")
   29|         elif expected_type == str:
   30|             if not isinstance(value, str):
   31|                 raise TypeError(f"Feature '{key}' expected str, got {type(value).__name__}")
   32|         elif expected_type == dict:
   33|             if not isinstance(value, dict):
   34|                 raise TypeError(f"Feature '{key}' expected dict, got {type(value).__name__}")
   35|     return True

### features.dataset_builder:extract_bitnet_features  (src/features/dataset_builder.py:101-115)
  101| def extract_bitnet_features(features: dict) -> list:
  102|     """
  103|     DEPRECATED: Use extract_feature_vector() instead.
  104| 
  105|     This function now delegates to extract_feature_vector() to maintain
  106|     backward compatibility. The previous silent fallback behavior for
  107|     unknown session/trend_bias values has been REMOVED — callers that
  108|     relied on fallback defaults must be updated.
  109|     """
  110|     warnings.warn(
  111|         "extract_bitnet_features() is deprecated. Use extract_feature_vector() instead.",
  112|         DeprecationWarning,
  113|         stacklevel=2,
  114|     )
  115|     return extract_feature_vector(features)

### features.dataset_builder:build_dataset  (src/features/dataset_builder.py:130-158)
  130| def build_dataset(records: list, output_path: str = None) -> list:
  131|     """Build full dataset from list of (features, label) tuples.
  132| 
  133|     EPIC-84 KEPT: grep-confirmed zero real callers repo-wide (the live
  134|     dataset-building path is config_layer.rr.rr_dataset_builder.build_dataset,
  135|     a different module) — these defaults are inert, not a live fallback.
  136|     """
  137|     dataset = []
  138|     for i, record in enumerate(records):
  139|         if isinstance(record, dict):
  140|             features = record.get("features", {})
  141|             label = record.get("label", 0)
  142|             meta = record.get("meta", None)
  143|         elif isinstance(record, (list, tuple)) and len(record) >= 2:
  144|             features = record[0]
  145|             label = record[1]
  146|             meta = record[2] if len(record) > 2 else None
  147|         else:
  148|             raise ValueError(f"Invalid record format at index {i}: {record}")
  149| 
  150|         entry = build_dataset_entry(features, label, meta)
  151|         dataset.append(entry)
  152| 
  153|     if output_path:
  154|         os.makedirs(os.path.dirname(output_path) if os.path.dirname(output_path) else ".", exist_ok=True)
  155|         with open(output_path, "w") as f:
  156|             json.dump(dataset, f, indent=2)
  157| 
  158|     return dataset

### features.dataset_builder:build_dataset_entry  (src/features/dataset_builder.py:118-127)
  118| def build_dataset_entry(features: dict, label: int, meta: dict = None) -> dict:
  119|     """Build a single dataset entry."""
  120|     vector = extract_feature_vector(features)
  121|     entry = {
  122|         "features": vector,
  123|         "label": label,
  124|     }
  125|     if meta:
  126|         entry["meta"] = meta
  127|     return entry

### features.dataset_builder:rr_to_class  (src/features/dataset_builder.py:168-185)
  168| def rr_to_class(rr: float) -> int:
  169|     """
  170|     Map pnl_rr_net float to 4-class label used by GaussianNBModel.
  171| 
  172|     Classes:
  173|       0 = loss      (rr < 0)
  174|       1 = small win (0 <= rr < 1)
  175|       2 = mid win   (1 <= rr < 2)
  176|       3 = big win   (rr >= 2)
  177|     """
  178|     if rr < 0:
  179|         return 0
  180|     elif rr < 1.0:
  181|         return 1
  182|     elif rr < 2.0:
  183|         return 2
  184|     else:
  185|         return 3
STUBS (callees outside this flow - signature + first docstring line only)
- features.dataset_builder:extract_feature_vector  src/features/dataset_builder.py:38  `def extract_feature_vector(features: dict) -> list:`  - Extract and order features into a canonical float vector for BitNet input.
TRIVIAL (omitted, <= 4 lines): compute_feature_hash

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


============================== PACKET A-0159 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0159 (tier A) - root features.dataset_validator:ValidationReport.is_trainable
- Intended behaviour (spec):
  [features] (authority: CLAUDE.md 4 (no lookahead; schema hash is load-bearing), F-029, F-051, F-061, F-107, F-118)
  - Features must be point-in-time (no future bars); centered swings are known non-PIT (F-051).
  - Canonical vector order/length is pinned by the schema hash; a change requires re-baselining.
  - `atr` is close-relative; price-unit ATR is atr*close. Names must match their values (F-107).
  - Pattern/geometry quantities have ONE producer (candle_math / derived_math); local re-derivations are defects (F-046, F-047).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): ValidationReport.is_trainable -> ValidationReport.print [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### features.dataset_validator:ValidationReport.print  (src/features/dataset_validator.py:78-101)
   78|     def print(self) -> None:
   79|         print(f"\n{'─'*55}")
   80|         print(f"  Dataset Validation Report")
   81|         print(f"{'─'*55}")
   82|         print(f"  Total log lines:       {self.total_lines:>6}")
   83|         print(f"  ENTRY records:         {self.entry_records:>6}")
   84|         print(f"  EXIT records:          {self.exit_records:>6}")
   85|         print(f"  REJECT records:        {self.reject_records:>6}")
   86|         print(f"  Paired trades:         {self.paired_trades:>6}")
   87|         print(f"  ─ Skipped (no outcome): {self.skipped_no_outcome:>5}")
   88|         print(f"  ─ Skipped (bad feat):  {self.skipped_bad_features:>6}")
   89|         print(f"  ─ Skipped (duplicate): {self.skipped_duplicate:>6}")
   90|         print(f"  ─ Skipped (parse err): {self.skipped_parse_error:>6}")
   91|         print(f"  Valid for training:    {self.valid_for_training:>6}  "
   92|               f"{'✅' if self.is_trainable else '❌ BELOW MINIMUM'}")
   93|         if self.warnings:
   94|             print(f"\n  Warnings:")
   95|             for w in self.warnings:
   96|                 print(f"    ⚠  {w}")
   97|         if self.errors:
   98|             print(f"\n  Errors:")
   99|             for e in self.errors:
  100|                 print(f"    ❌ {e}")
  101|         print(f"{'─'*55}\n")
TRIVIAL (omitted, <= 4 lines): ValidationReport.is_trainable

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

