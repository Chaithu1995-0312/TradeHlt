
============================== PACKET A-0188 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0188 (tier A) - root features.market_shape:MarketShapeClassifier.__init__
- Intended behaviour (spec):
  [features] (authority: CLAUDE.md 4 (no lookahead; schema hash is load-bearing), F-029, F-051, F-061, F-107, F-118)
  - Features must be point-in-time (no future bars); centered swings are known non-PIT (F-051).
  - Canonical vector order/length is pinned by the schema hash; a change requires re-baselining.
  - `atr` is close-relative; price-unit ATR is atr*close. Names must match their values (F-107).
  - Pattern/geometry quantities have ONE producer (candle_math / derived_math); local re-derivations are defects (F-046, F-047).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): MarketShapeClassifier.__init__ -> MarketContextBuilder.__init__ -> MarketContextBuilder.features_of [i]
- Called from: research.adapters.shape_signal_source:ShapeSignalSource._classifier, research.shape_statistics:ShapeStatisticsBuilder.__init__, scripts.research.build_bar_matrix:build_bar_matrix, scripts.research.xauusd_episode_semantic_reconstruction:main

CODE (only these functions are under review; STUBS are context only)
### features.market_shape:MarketShapeClassifier.__init__  (src/features/market_shape.py:75-136)
   75|     def __init__(self, builder: MarketContextBuilder | None = None,
   76|                  spec_path: Path | None = None):
   77|         self._builder = builder if builder is not None else MarketContextBuilder()
   78|         path = spec_path if spec_path is not None else _SHAPES_PATH
   79|         raw = yaml.safe_load(path.read_text(encoding="utf-8"))
   80|         if not isinstance(raw, dict):
   81|             raise ValueError(f"market shapes spec {path} did not parse to a mapping")
   82| 
   83|         # ── projection: known, non-empty, populated dimensions only ──────────
   84|         projection = raw.get("projection")
   85|         if not projection or not isinstance(projection, list):
   86|             raise ValueError("market_shapes.yaml: `projection` must be a non-empty list")
   87|         unknown_dims = [d for d in projection if d not in self._builder.dimensions]
   88|         if unknown_dims:
   89|             raise ValueError(
   90|                 f"market_shapes.yaml: projection names unknown/unpopulated dimensions "
   91|                 f"{unknown_dims} (known: {list(self._builder.dimensions)})"
   92|             )
   93|         self._projection: tuple[str, ...] = tuple(projection)
   94| 
   95|         # Features whose category is inside the projection — the only legal predicate targets.
   96|         enc = self._builder._encoder  # same package; the builder owns the encoder
   97|         projected_features = {
   98|             f for dim in self._projection for f in self._builder.features_of(dim)
   99|             if enc.spec(f).vector_index is not None
  100|         }
  101| 
  102|         # ── shapes: strict validation, order = precedence ────────────────────
  103|         shapes: list[ShapeSpec] = []
  104|         seen: set[str] = set()
  105|         for entry in (raw.get("shapes") or []):
  106|             name = entry.get("name")
  107|             if not name or name in seen:
  108|                 raise ValueError(f"market_shapes.yaml: missing/duplicate shape name {name!r}")
  109|             seen.add(name)
  110|             when_raw = entry.get("when")
  111|             if not when_raw:
  112|                 raise ValueError(f"market_shapes.yaml: shape {name!r} has an empty `when`")
  113|             when: dict[str, tuple[str, ...]] = {}
  114|             for feat, allowed in when_raw.items():
  115|                 if feat not in projected_features:
  116|                     raise ValueError(
  117|                         f"market_shapes.yaml: shape {name!r} references {feat!r}, which is not a "
  118|                         f"vector-bound stateful feature inside the projection {self._projection}"
  119|                     )
  120|                 declared = set(enc.spec(feat).value_to_state.values())
  121|                 bad = [s for s in allowed if s not in declared]
  122|                 if bad:
  123|                     raise ValueError(
  124|                         f"market_shapes.yaml: shape {name!r}: {feat!r} has no declared state(s) "
  125|                         f"{bad} (declared: {sorted(declared)})"
  126|                     )
  127|                 when[feat] = tuple(allowed)
  128|             shapes.append(ShapeSpec(
  129|                 name=str(name),
  130|                 family=str(entry.get("family") or name),
  131|                 when=when,
  132|                 description=str(entry.get("description") or ""),
  133|             ))
  134|         if not shapes:
  135|             raise ValueError("market_shapes.yaml: no shapes declared")
  136|         self._shapes: tuple[ShapeSpec, ...] = tuple(shapes)

### features.market_context:MarketContextBuilder.__init__  (src/features/market_context.py:226-254)
  226|     def __init__(self, encoder: FeatureStateEncoder | None = None,
  227|                  ontology: dict | None = None):
  228|         ont = ontology if ontology is not None else load_ontology()
  229|         self._encoder = encoder if encoder is not None else FeatureStateEncoder(ont)
  230| 
  231|         vocabulary = list((ont.get("spec_schema") or {}).get("category_vocabulary") or [])
  232|         if not vocabulary:
  233|             raise ValueError("ontology spec_schema.category_vocabulary is missing/empty")
  234| 
  235|         # category -> feature names, in vocabulary order; features alphabetical within.
  236|         by_category: dict[str, list[str]] = {}
  237|         for name in self._encoder.stateful_features:
  238|             sf = self._encoder.spec(name)
  239|             if sf.category not in vocabulary:
  240|                 raise ValueError(
  241|                     f"stateful feature {name!r} declares category {sf.category!r} "
  242|                     "outside spec_schema.category_vocabulary — cannot be ordered"
  243|                 )
  244|             by_category.setdefault(sf.category, []).append(name)
  245|         self._dimension_order: tuple[str, ...] = tuple(
  246|             c for c in vocabulary if c in by_category
  247|         )
  248|         self._by_category: dict[str, tuple[str, ...]] = {
  249|             c: tuple(sorted(by_category[c])) for c in self._dimension_order
  250|         }
  251|         self._required = set(self._encoder.vector_bound_features)
  252|         self._allowed = set(self._encoder.stateful_features)
  253|         # Continuous remainder is declared gap material — never banded here.
  254|         self._unresolved_continuous: tuple[str, ...] = tuple(self._encoder.continuous_features)
STUBS (callees outside this flow - signature + first docstring line only)
- features.registry._loader:load_ontology  src/features/registry/_loader.py:13  `def load_ontology(path: Path | None = None) -> dict:`  - Load and return the market ontology dict. Lazy PyYAML import.
- features.feature_states:FeatureStateEncoder.__init__  src/features/feature_states.py:68  `def __init__(self, ontology: dict | None = None):`
TRIVIAL (omitted, <= 4 lines): MarketContextBuilder.features_of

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


============================== PACKET A-0189 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0189 (tier A) - root features.market_shape:MarketShapeClassifier.survey
- Intended behaviour (spec):
  [features] (authority: CLAUDE.md 4 (no lookahead; schema hash is load-bearing), F-029, F-051, F-061, F-107, F-118)
  - Features must be point-in-time (no future bars); centered swings are known non-PIT (F-051).
  - Canonical vector order/length is pinned by the schema hash; a change requires re-baselining.
  - `atr` is close-relative; price-unit ATR is atr*close. Names must match their values (F-107).
  - Pattern/geometry quantities have ONE producer (candle_math / derived_math); local re-derivations are defects (F-046, F-047).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): MarketShapeClassifier.survey -> MarketShapeClassifier.classify_vector -> MarketShapeClassifier.classify_context -> MarketContextBuilder.build_from_vector [i]
- Called from: scripts.research.xauusd_episode_semantic_reconstruction:_reconstruct_one

CODE (only these functions are under review; STUBS are context only)
### features.market_shape:MarketShapeClassifier.survey  (src/features/market_shape.py:195-206)
  195|     def survey(self, vectors: Sequence[Sequence[float]]) -> dict[str, dict[str, int]]:
  196|         """Corpus summary: occurrence counts by label, family, and fine shape_id."""
  197|         by_label: dict[str, int] = {}
  198|         by_family: dict[str, int] = {}
  199|         by_id: dict[str, int] = {}
  200|         for v in vectors:
  201|             s = self.classify_vector(v)
  202|             by_label[s.label] = by_label.get(s.label, 0) + 1
  203|             fam = s.family if s.family is not None else "UNNAMED"
  204|             by_family[fam] = by_family.get(fam, 0) + 1
  205|             by_id[s.shape_id] = by_id.get(s.shape_id, 0) + 1
  206|         return {"by_label": by_label, "by_family": by_family, "by_shape_id": by_id}

### features.market_shape:MarketShapeClassifier.classify_context  (src/features/market_shape.py:151-189)
  151|     def classify_context(self, ctx: MarketContext) -> MarketShape:
  152|         """Assign the shape identity for one bar's Market Context."""
  153|         # Project: only the declared structure dimensions participate in identity.
  154|         projected: dict[str, str] = {}
  155|         parts: list[str] = []
  156|         x_markers: list[str] = []
  157|         for dim in self._projection:
  158|             feats = ctx.dimensions.get(dim)
  159|             if feats is None:
  160|                 raise ValueError(
  161|                     f"classify_context(): context is missing projected dimension {dim!r} — "
  162|                     "build it from the full canonical input first"
  163|                 )
  164|             parts.append(f"{dim}[" + ",".join(f"{f}={s}" for f, s in feats.items()) + "]")
  165|             for f, s in feats.items():
  166|                 projected[f] = s
  167|                 if s.startswith(X_PREFIX):
  168|                     x_markers.append(f"{f}={s}")
  169| 
  170|         projected_signature = "|".join(parts)
  171|         shape_id = SHAPE_ID_PREFIX + hashlib.sha256(
  172|             projected_signature.encode()
  173|         ).hexdigest()[:16]
  174| 
  175|         # First-match naming. An X_ state equals no declared state, so drifted bars
  176|         # can only resolve UNNAMED — drift never silently wears a shape name.
  177|         name = family = None
  178|         for spec in self._shapes:
  179|             if all(projected[f] in allowed for f, allowed in spec.when.items()):
  180|                 name, family = spec.name, spec.family
  181|                 break
  182| 
  183|         return MarketShape(
  184|             shape_id=shape_id,
  185|             name=name,
  186|             family=family,
  187|             projected_signature=projected_signature,
  188|             x_markers=tuple(x_markers),
  189|         )
STUBS (callees outside this flow - signature + first docstring line only)
- features.market_context:MarketContextBuilder.build  src/features/market_context.py:274  `def build(`  - Aggregate a {feature: state} mapping (encoder output) into a MarketContext.
TRIVIAL (omitted, <= 4 lines): MarketShapeClassifier.classify_vector, MarketContextBuilder.build_from_vector

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.classify_vector[2], ?.sha256[2]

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


============================== PACKET A-0190 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0190 (tier A) - root features.model_evidence:ModelDeclaration.produces
- Intended behaviour (spec):
  [features] (authority: CLAUDE.md 4 (no lookahead; schema hash is load-bearing), F-029, F-051, F-061, F-107, F-118)
  - Features must be point-in-time (no future bars); centered swings are known non-PIT (F-051).
  - Canonical vector order/length is pinned by the schema hash; a change requires re-baselining.
  - `atr` is close-relative; price-unit ATR is atr*close. Names must match their values (F-107).
  - Pattern/geometry quantities have ONE producer (candle_math / derived_math); local re-derivations are defects (F-046, F-047).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): ModelDeclaration.produces -> StorySnapshot.to_dict [i] -> ModelEvidence.to_dict [i] -> EvidenceSet.describe [i] -> EvidenceSet.to_dict [i] -> ModelEvidenceBuilder.__init__ [i] -> load_active_models -> _is_model_section
- Called from: scripts.analysis.model_evidence_survey:main, scripts.research.xauusd_episode_semantic_reconstruction:main

CODE (only these functions are under review; STUBS are context only)
### features.model_evidence:StorySnapshot.to_dict  (src/features/model_evidence.py:152-159)
  152|     def to_dict(self) -> dict[str, Any]:
  153|         return {
  154|             "crt_state": self.crt_state,
  155|             "crt_direction": self.crt_direction,
  156|             "context_direction": self.context_direction,
  157|             "shape_direction": self.shape_direction,
  158|             "shape_name": self.shape_name,
  159|         }

### features.model_evidence:ModelEvidence.to_dict  (src/features/model_evidence.py:183-203)
  183|     def to_dict(self) -> dict[str, Any]:
  184|         return {
  185|             "model_id": self.model_id,
  186|             "producer": self.producer or self.model_id,
  187|             "engine_key": self.engine_key,
  188|             "question": self.question,
  189|             "result": self.value,
  190|             "value": self.value,
  191|             "score": self.value,
  192|             "rendered": self.rendered,
  193|             "semantic": self.semantic,
  194|             "score_semantics": self.score_semantics or self.semantic,
  195|             "status": self.status,
  196|             "reason": self.reason,
  197|             "availability": self.availability,
  198|             "direction": self.direction,
  199|             "applicability": self.applicability,
  200|             "relationship_to_story": self.relationship_to_story,
  201|             "story_refs": dict(self.story_refs),
  202|             "provenance": self.provenance,
  203|         }

### features.model_evidence:EvidenceSet.describe  (src/features/model_evidence.py:222-239)
  222|     def describe(self) -> str:
  223|         """Human rendering — the literal 'what does each model say?' answer."""
  224|         lines = [
  225|             f"{ev.model_id}: {ev.rendered} ({ev.semantic}) <- {ev.question} "
  226|             f"[avail={ev.availability} dir={ev.direction} rel={ev.relationship_to_story}]"
  227|             for ev in self.evidence.values()
  228|         ]
  229|         for model_id in self.absent:
  230|             lines.append(f"{model_id}: ABSENT (declared, produces no engine result)")
  231|         if self.crt_story is not None:
  232|             lines.append(f"CRT_STORY: {self.crt_story}")
  233|         if self.crt_testimony is not None:
  234|             lines.append(
  235|                 f"CRT_TESTIMONY: score={self.crt_testimony.get('value')} "
  236|                 f"semantic={self.crt_testimony.get('semantic')} "
  237|                 f"(separate from CRT chapter)"
  238|             )
  239|         return "\n".join(lines)

### features.model_evidence:EvidenceSet.to_dict  (src/features/model_evidence.py:241-253)
  241|     def to_dict(self) -> dict[str, Any]:
  242|         return {
  243|             "evidence": {mid: ev.to_dict() for mid, ev in self.evidence.items()},
  244|             "signature": self.signature,
  245|             "evidence_hash": self.evidence_hash,
  246|             "absent": list(self.absent),
  247|             "absent_records": dict(self.absent_records),
  248|             "x_markers": list(self.x_markers),
  249|             "story_snapshot": self.story_snapshot,
  250|             "provenance": list(self.provenance),
  251|             "crt_story": self.crt_story,
  252|             "crt_testimony": self.crt_testimony,
  253|         }

### features.model_evidence:ModelEvidenceBuilder.__init__  (src/features/model_evidence.py:376-437)
  376|     def __init__(self, document: dict | None = None):
  377|         doc = document if document is not None else load_active_models()
  378| 
  379|         declarations: list[ModelDeclaration] = []
  380|         for model_id, section in doc.items():
  381|             if not _is_model_section(section):
  382|                 continue
  383|             runtime = section["runtime"]
  384|             for field_name in ("engine_key", "output_field", "output_semantic", "active"):
  385|                 if field_name not in runtime:
  386|                     raise ValueError(
  387|                         f"model {model_id!r} does not declare runtime.{field_name} — every model must "
  388|                         "state its Layer-7 evidence binding (use null when it produces no "
  389|                         "engine result). No defaults: an undeclared binding is a registry gap."
  390|                     )
  391|             engine_key = runtime["engine_key"]
  392|             output_field = runtime["output_field"]
  393|             semantic = runtime["output_semantic"]
  394| 
  395|             if engine_key is not None and not isinstance(engine_key, str):
  396|                 raise ValueError(
  397|                     f"model {model_id!r} declares a non-string runtime.engine_key "
  398|                     f"{engine_key!r} — expected a slot name or null"
  399|                 )
  400|             if engine_key is not None and not output_field:
  401|                 raise ValueError(
  402|                     f"model {model_id!r} declares engine_key {engine_key!r} but no "
  403|                     "runtime.output_field — a producer must name the field carrying its value"
  404|                 )
  405|             if not semantic or not isinstance(semantic, str):
  406|                 raise ValueError(
  407|                     f"model {model_id!r} declares no runtime.output_semantic — a value without "
  408|                     "a declared meaning is exactly what this layer exists to prevent"
  409|                 )
  410| 
  411|             declarations.append(ModelDeclaration(
  412|                 model_id=model_id,
  413|                 question=str(section["intent"]["question"]),
  414|                 engine_key=engine_key,
  415|                 output_field=output_field,
  416|                 output_semantic=semantic,
  417|                 status=str(section["status"]),
  418|                 runtime_active=bool(runtime["active"]),   # strict — declared by every model
  419|             ))
  420| 
  421|         if not declarations:
  422|             raise ValueError("active_models.yaml declares no models — refusing to build")
  423| 
  424|         seen: dict[str, str] = {}
  425|         for decl in declarations:
  426|             if decl.engine_key is None:
  427|                 continue
  428|             if decl.engine_key in seen:
  429|                 raise ValueError(
  430|                     f"engine_key {decl.engine_key!r} is claimed by both {seen[decl.engine_key]!r} "
  431|                     f"and {decl.model_id!r} — one slot, one owner"
  432|                 )
  433|             seen[decl.engine_key] = decl.model_id
  434| 
  435|         self._declarations: tuple[ModelDeclaration, ...] = tuple(declarations)
  436|         self._by_id = {d.model_id: d for d in declarations}
  437|         self._by_engine_key = {d.engine_key: d for d in declarations if d.produces}

### features.model_evidence:load_active_models  (src/features/model_evidence.py:256-263)
  256| def load_active_models(path: Path | None = None) -> dict:
  257|     """Read active_models.yaml. Separate from the class so tests can inject a document."""
  258|     src = path if path is not None else _ACTIVE_MODELS_PATH
  259|     with open(src, encoding="utf-8") as fh:
  260|         doc = yaml.safe_load(fh)
  261|     if not isinstance(doc, dict):
  262|         raise ValueError(f"{src} did not parse to a mapping")
  263|     return doc

### features.model_evidence:_is_model_section  (src/features/model_evidence.py:266-281)
  266| def _is_model_section(section: Any) -> bool:
  267|     """A MODEL is a section that declares a question it answers, plus runtime + status.
  268| 
  269|     This discriminator is structural, not a hardcoded name list: `strategies`, `engine_runner`,
  270|     `philosophy` and `feature_lineage` carry an `intent` block but no `intent.question` — they
  271|     are orchestration/doctrine, not evidence producers.
  272|     """
  273|     if not isinstance(section, dict):
  274|         return False
  275|     intent = section.get("intent")
  276|     return (
  277|         isinstance(intent, dict)
  278|         and bool(intent.get("question"))
  279|         and isinstance(section.get("runtime"), dict)
  280|         and section.get("status") is not None
  281|     )
TRIVIAL (omitted, <= 4 lines): ModelDeclaration.produces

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


============================== PACKET A-0192 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0192 (tier A) - root features.model_evidence:ModelEvidenceBuilder.build
- Intended behaviour (spec):
  [features] (authority: CLAUDE.md 4 (no lookahead; schema hash is load-bearing), F-029, F-051, F-061, F-107, F-118)
  - Features must be point-in-time (no future bars); centered swings are known non-PIT (F-051).
  - Canonical vector order/length is pinned by the schema hash; a change requires re-baselining.
  - `atr` is close-relative; price-unit ATR is atr*close. Names must match their values (F-107).
  - Pattern/geometry quantities have ONE producer (candle_math / derived_math); local re-derivations are defects (F-046, F-047).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): ModelEvidenceBuilder.build -> _extract_declared_direction -> _classify_relationship -> _dir_sign
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### features.model_evidence:ModelEvidenceBuilder.build  (src/features/model_evidence.py:466-673)
  466|     def build(
  467|         self,
  468|         engine_results: Mapping[str, Mapping[str, Any]],
  469|         *,
  470|         story: StorySnapshot | Mapping[str, Any] | None = None,
  471|     ) -> EvidenceSet:
  472|         """Raw EngineRunner engine_results -> EvidenceSet. Reads only; computes nothing.
  473| 
  474|         Optional *story* supplies CRT/context/shape surfaces for relationship_to_story
  475|         classification. It never alters scores, semantics, or availability.
  476|         """
  477|         story_snap: StorySnapshot | None
  478|         if story is None:
  479|             story_snap = None
  480|         elif isinstance(story, StorySnapshot):
  481|             story_snap = story
  482|         elif isinstance(story, Mapping):
  483|             story_snap = StorySnapshot(
  484|                 crt_state=story.get("crt_state"),
  485|                 crt_direction=story.get("crt_direction"),
  486|                 context_direction=story.get("context_direction"),
  487|                 shape_direction=story.get("shape_direction"),
  488|                 shape_name=story.get("shape_name"),
  489|             )
  490|         else:
  491|             raise TypeError(f"story must be StorySnapshot|mapping|None, got {type(story)}")
  492| 
  493|         undeclared = sorted(set(engine_results) - set(self._by_engine_key))
  494|         if undeclared:
  495|             raise KeyError(
  496|                 f"build(): engine_results carries slots with no declaring model: {undeclared} "
  497|                 "— declare them in active_models.yaml (runtime.engine_key). An undeclared "
  498|                 "producer is a registry gap, never a silent pass-through."
  499|             )
  500|         missing = sorted(
  501|             d.engine_key for d in self._declarations
  502|             if d.produces and d.engine_key not in engine_results
  503|         )
  504|         if missing:
  505|             raise KeyError(
  506|                 f"build(): declared producers absent from engine_results: {missing} "
  507|                 "(no defaults — a missing model is not a neutral model)"
  508|             )
  509| 
  510|         evidence: dict[str, ModelEvidence] = {}
  511|         x_markers: list[str] = []
  512|         for decl in self._declarations:
  513|             if not decl.produces:
  514|                 continue
  515|             result = engine_results[decl.engine_key]           # type: ignore[index]
  516|             if not isinstance(result, Mapping):
  517|                 raise TypeError(
  518|                     f"build(): engine_results[{decl.engine_key!r}] is {type(result).__name__}, "
  519|                     "expected a mapping"
  520|                 )
  521|             if decl.output_field not in result:
  522|                 raise KeyError(
  523|                     f"build(): {decl.model_id!r} declares output_field "
  524|                     f"{decl.output_field!r} but engine_results[{decl.engine_key!r}] does not "
  525|                     f"carry it (has: {sorted(result)}) — the producer changed shape"
  526|                 )
  527|             # Producer-vs-registry semantic cross-check. Some engines self-declare what their
  528|             # number means (candle_commitment emits `semantic`). When they do, the declaration here MUST
  529|             # agree — a silent divergence between producer and registry is precisely the class
  530|             # of defect this layer exists to make impossible.
  531|             emitted_semantic = result.get("semantic")
  532|             if emitted_semantic is not None and str(emitted_semantic) != decl.output_semantic:
  533|                 raise ValueError(
  534|                     f"build(): {decl.model_id!r} declares output_semantic "
  535|                     f"{decl.output_semantic!r} but engine_results[{decl.engine_key!r}] "
  536|                     f"self-declares {str(emitted_semantic)!r} — producer and registry disagree "
  537|                     "about what the value MEANS. Reconcile active_models.yaml with the engine."
  538|                 )
  539| 
  540|             raw = result[decl.output_field]
  541|             # bool is a subclass of int, so float(True)==1.0 would silently turn a flag into a
  542|             # score. A boolean is a gate outcome, not a measurement — refuse to coerce it.
  543|             if isinstance(raw, bool):
  544|                 raise TypeError(
  545|                     f"build(): {decl.model_id!r} declares output_field {decl.output_field!r} "
  546|                     f"but engine_results[{decl.engine_key!r}][{decl.output_field!r}] is a bool "
  547|                     "— a flag is not a score; point output_field at the measured value"
  548|                 )
  549|             try:
  550|                 value = float(raw)
  551|             except (TypeError, ValueError):
  552|                 value, rendered = None, f"{X_PREFIX}NON_NUMERIC({raw!r})"
  553|             else:
  554|                 if math.isfinite(value):
  555|                     rendered = f"{value:.{_VALUE_PRECISION}f}"
  556|                 else:
  557|                     value, rendered = None, f"{X_PREFIX}NON_FINITE({raw!r})"
  558|             if rendered.startswith(X_PREFIX):
  559|                 x_markers.append(f"{decl.model_id}={rendered}")
  560| 
  561|             reason = result.get("reason")
  562|             producer_direction = _extract_declared_direction(result)
  563|             rel, applicability = _classify_relationship(
  564|                 decl, producer_direction=producer_direction, story=story_snap
  565|             )
  566|             if rel not in RELATIONSHIP_VOCAB:
  567|                 raise ValueError(f"internal: illegal relationship {rel!r}")
  568| 
  569|             story_refs: dict[str, Any] = {}
  570|             if story_snap is not None:
  571|                 story_refs = {
  572|                     "crt_state": story_snap.crt_state,
  573|                     "crt_direction": story_snap.crt_direction,
  574|                     "context_direction": story_snap.context_direction,
  575|                     "shape_direction": story_snap.shape_direction or story_snap.shape_name,
  576|                 }
  577| 
  578|             evidence[decl.model_id] = ModelEvidence(
  579|                 model_id=decl.model_id,
  580|                 engine_key=decl.engine_key,                    # type: ignore[arg-type]
  581|                 question=decl.question,
  582|                 value=value,
  583|                 rendered=rendered,
  584|                 semantic=decl.output_semantic,
  585|                 status=decl.status,
  586|                 reason=None if reason is None else str(reason),
  587|                 producer=decl.model_id,
  588|                 score_semantics=decl.output_semantic,
  589|                 availability=AVAILABILITY_PRESENT,
  590|                 direction=producer_direction,
  591|                 applicability=applicability,
  592|                 relationship_to_story=rel,
  593|                 story_refs=story_refs,
  594|                 provenance=(
  595|                     f"active_models.yaml#{decl.model_id} "
  596|                     f"(engine_key={decl.engine_key}, output_field={decl.output_field}, "
  597|                     f"output_semantic={decl.output_semantic})"
  598|                 ),
  599|             )
  600| 
  601|         # Absent models: structured records (not dropped).
  602|         absent_ids = tuple(d.model_id for d in self._declarations if not d.produces)
  603|         absent_records: dict[str, dict[str, Any]] = {}
  604|         for decl in self._declarations:
  605|             if decl.produces:
  606|                 continue
  607|             absent_records[decl.model_id] = {
  608|                 "model_id": decl.model_id,
  609|                 "producer": decl.model_id,
  610|                 "question": decl.question,
  611|                 "availability": AVAILABILITY_ABSENT,
  612|                 "value": None,
  613|                 "score": None,
  614|                 "score_semantics": decl.output_semantic,
  615|                 "semantic": decl.output_semantic,
  616|                 "direction": DIRECTION_UNKNOWN,
  617|                 "applicability": APPLICABILITY_NOT_APPLICABLE,
  618|                 "relationship_to_story": REL_NOT_APPLICABLE,
  619|                 "status": decl.status,
  620|                 "runtime_active": decl.runtime_active,
  621|                 "provenance": (
  622|                     f"active_models.yaml#{decl.model_id} "
  623|                     f"(engine_key=null; declared non-producing)"
  624|                 ),
  625|             }
  626| 
  627|         signature = "|".join(
  628|             f"{ev.model_id}={ev.semantic}:{ev.rendered}" for ev in evidence.values()
  629|         )
  630| 
  631|         crt_story = None
  632|         crt_testimony = None
  633|         if story_snap is not None and (
  634|             story_snap.crt_state is not None or story_snap.crt_direction is not None
  635|         ):
  636|             crt_story = {
  637|                 "state": story_snap.crt_state,
  638|                 "direction": story_snap.crt_direction,
  639|                 "surface": "CRT_STORY",
  640|                 "note": "Market structure chapter from CRT runtime — not a model score.",
  641|             }
  642|         if _CRT_MODEL_ID in evidence:
  643|             crt_ev = evidence[_CRT_MODEL_ID]
  644|             crt_testimony = {
  645|                 "producer": crt_ev.producer,
  646|                 "question": crt_ev.question,
  647|                 "value": crt_ev.value,
  648|                 "semantic": crt_ev.semantic,
  649|                 "score_semantics": crt_ev.score_semantics,
  650|                 "relationship_to_story": crt_ev.relationship_to_story,
  651|                 "surface": "CRT_TESTIMONY",
  652|                 "note": (
  653|                     "structure_rule_score answers the producer question; "
  654|                     "it does not redefine CRT chapter membership (POL-O12)."
  655|                 ),
  656|             }
  657| 
  658|         return EvidenceSet(
  659|             evidence=evidence,
  660|             signature=signature,
  661|             evidence_hash=hashlib.sha256(signature.encode()).hexdigest()[:16],
  662|             absent=absent_ids,
  663|             x_markers=tuple(x_markers),
  664|             absent_records=absent_records,
  665|             story_snapshot=story_snap.to_dict() if story_snap else None,
  666|             provenance=(
  667|                 "active_models.yaml",
  668|                 "features.model_evidence.ModelEvidenceBuilder",
  669|                 "no_spine_import",
  670|             ),
  671|             crt_story=crt_story,
  672|             crt_testimony=crt_testimony,
  673|         )

### features.model_evidence:_extract_declared_direction  (src/features/model_evidence.py:284-305)
  284| def _extract_declared_direction(result: Mapping[str, Any]) -> str:
  285|     """Return producer-declared direction only when explicitly present and legitimate.
  286| 
  287|     Quality scores never imply direction. Only an explicit direction-like field with a
  288|     directional token is accepted; otherwise UNKNOWN.
  289|     """
  290|     for key in ("direction", "dir", "trade_direction"):
  291|         if key not in result:
  292|             continue
  293|         raw = result[key]
  294|         if raw is None:
  295|             continue
  296|         s = str(raw).strip().upper()
  297|         if s in ("LONG", "SHORT", "BUY", "SELL", "BULL", "BEAR", "1", "-1"):
  298|             if s in ("BUY", "BULL", "1"):
  299|                 return "LONG"
  300|             if s in ("SELL", "BEAR", "-1"):
  301|                 return "SHORT"
  302|             return s
  303|         # Present but non-directional — still not inventable as market direction.
  304|         return DIRECTION_UNKNOWN
  305|     return DIRECTION_UNKNOWN

### features.model_evidence:_classify_relationship  (src/features/model_evidence.py:325-370)
  325| def _classify_relationship(
  326|     decl: ModelDeclaration,
  327|     *,
  328|     producer_direction: str,
  329|     story: StorySnapshot | None,
  330| ) -> tuple[str, str]:
  331|     """Return (relationship_to_story, applicability).
  332| 
  333|     Fail-closed rules:
  334|     - CRT structure_rule_score vs CRT chapter → NOT_APPLICABLE (different questions; POL-O12)
  335|     - Quality semantics without declared direction mapping → UNKNOWN
  336|     - Only when producer_direction is known AND story direction is known may SUPPORTS/CONTRADICTS
  337|       fire — never from score magnitude.
  338|     """
  339|     semantic = decl.output_semantic
  340| 
  341|     # CRT score is testimony about structure validity, not the chapter label.
  342|     if decl.model_id == _CRT_MODEL_ID or semantic == "structure_rule_score":
  343|         if story is not None and story.crt_state:
  344|             return REL_NOT_APPLICABLE, APPLICABILITY_NOT_APPLICABLE
  345|         return REL_UNKNOWN, APPLICABILITY_APPLICABLE
  346| 
  347|     # Quality testimony: no declared mapping from score → story direction.
  348|     if semantic in _QUALITY_TESTIMONY_SEMANTICS:
  349|         if producer_direction == DIRECTION_UNKNOWN:
  350|             return REL_UNKNOWN, APPLICABILITY_APPLICABLE
  351|         # Rare path: producer emitted a real direction — compare to story if available.
  352|         if story is None:
  353|             return REL_UNKNOWN, APPLICABILITY_APPLICABLE
  354|         story_dirs = [
  355|             _dir_sign(story.crt_direction),
  356|             _dir_sign(story.context_direction),
  357|             _dir_sign(story.shape_direction or story.shape_name),
  358|         ]
  359|         story_dirs = [d for d in story_dirs if d != 0]
  360|         pd = _dir_sign(producer_direction)
  361|         if pd == 0 or not story_dirs:
  362|             return REL_UNKNOWN, APPLICABILITY_APPLICABLE
  363|         if all(d == pd for d in story_dirs):
  364|             return REL_SUPPORTS, APPLICABILITY_APPLICABLE
  365|         if any(d == -pd for d in story_dirs):
  366|             return REL_CONTRADICTS, APPLICABILITY_APPLICABLE
  367|         return REL_NEUTRAL, APPLICABILITY_APPLICABLE
  368| 
  369|     # Unknown semantic class — do not invent.
  370|     return REL_UNKNOWN, APPLICABILITY_UNKNOWN

### features.model_evidence:_dir_sign  (src/features/model_evidence.py:308-322)
  308| def _dir_sign(token: Any) -> int:
  309|     if token is None:
  310|         return 0
  311|     s = str(token).upper()
  312|     if any(t in s for t in ("LONG", "BUY", "BULL")) or s == "1":
  313|         return 1
  314|     if any(t in s for t in ("SHORT", "SELL", "BEAR")) or s == "-1":
  315|         return -1
  316|     # Shape/trend names with bull/bear
  317|     sl = str(token).lower()
  318|     if "bull" in sl:
  319|         return 1
  320|     if "bear" in sl:
  321|         return -1
  322|     return 0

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


============================== PACKET A-0193 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0193 (tier A) - root features.parent_candle:ParentCandleBuilder.push
- Intended behaviour (spec):
  [features] (authority: CLAUDE.md 4 (no lookahead; schema hash is load-bearing), F-029, F-051, F-061, F-107, F-118)
  - Features must be point-in-time (no future bars); centered swings are known non-PIT (F-051).
  - Canonical vector order/length is pinned by the schema hash; a change requires re-baselining.
  - `atr` is close-relative; price-unit ATR is atr*close. Names must match their values (F-107).
  - Pattern/geometry quantities have ONE producer (candle_math / derived_math); local re-derivations are defects (F-046, F-047).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): ParentCandleBuilder.push -> period_key -> _hour_grid_start -> _aggregate
- Called from: charts.chart_series:downsample_states, research.sujan_crt.geometry:closed_parents, runtime.crt_bar_driver:HTFBuilder.parent_candle, runtime.crt_bar_driver:HTFBuilder.push
KNOWN (already recorded - do NOT re-report these):
- F-075: A real calendar-true HTF parent candle + 3-candle CRT construct (C1/C2/C3) now exists and is wired as a parent-timeframe bias gate, ON by de

CODE (only these functions are under review; STUBS are context only)
### features.parent_candle:ParentCandleBuilder.push  (src/features/parent_candle.py:84-102)
   84|     def push(self, candle) -> bool:
   85|         """Feed one child candle (must arrive in chronological order — same contract as
   86|         `resample.resample`/`HTFBuilder.push`). Returns True iff this push closed a period
   87|         (a new parent candle is now the most recent entry in `parent_history`)."""
   88|         key = period_key(candle.timestamp, self.rule, self.calendar)
   89|         if self._cur_key is None:
   90|             self._cur_key = key
   91|             self._buffer = [candle]
   92|             return False
   93|         if key != self._cur_key:
   94|             parent = _aggregate(self._buffer, period_start(self._cur_key, self.rule, self.calendar),
   95|                                 self._period_idx)
   96|             self._history.append(parent)
   97|             self._period_idx += 1
   98|             self._cur_key = key
   99|             self._buffer = [candle]
  100|             return True
  101|         self._buffer.append(candle)
  102|         return False

### features.calendar_periods:period_key  (src/features/calendar_periods.py:144-163)
  144| def period_key(ts: datetime, rule: str, calendar=None):
  145|     """Unified bucket key for ANY supported rule (hour-grid or calendar).
  146| 
  147|     Hour-grid rules (H1/H4/D1): the key IS the bucket-start timestamp (matching
  148|     `research.resample.bucket_floor`'s convention). Calendar rules (W1/MN1): the key is the
  149|     `(year, week|month)` tuple from `calendar_key`. `period_start` converts either key back to
  150|     a canonical bucket-start timestamp — for hour-grid rules that is the identity function.
  151| 
  152|     `calendar` (CH-corpus-clock-contract-v1): a `features.market_calendar.CalendarSpec`. `ts` is
  153|     canonical UTC; buckets are cut on the calendar WALL time (the market day starts at wall
  154|     00:00), so the key lives in the wall frame and `period_start(key, rule, calendar)` maps it
  155|     back to a UTC label. `None` = bucket `ts` as given (UTC / constructed data).
  156|     """
  157|     if calendar is not None:
  158|         ts = calendar.wall(ts)
  159|     if rule in HOUR_GRID_HOURS:
  160|         return _hour_grid_start(ts, HOUR_GRID_HOURS[rule])
  161|     if rule in CALENDAR_RULES:
  162|         return calendar_key(ts, rule)
  163|     raise ValueError(f"period_key: unsupported rule '{rule}' (expected one of {ALL_PERIOD_RULES})")

### features.parent_candle:_aggregate  (src/features/parent_candle.py:41-59)
   41| def _aggregate(children: list, timestamp, index: int) -> "Candle":
   42|     """Shared OHLC aggregation — identical contract to `resample._emit` /
   43|     `calendar_periods._emit` (open=first, high=max, low=min, close=last,
   44|     volume=Decimal-exact sum). Defined once here rather than importing either sibling's
   45|     private helper, matching the `weekly_sweep` isolation precedent (reimplement the small
   46|     shared arithmetic locally instead of reaching into another module's underscored API).
   47|     """
   48|     from config_layer.crt_engine_v2 import Candle
   49| 
   50|     vol = sum((Decimal(str(c.volume)) for c in children), Decimal(0))
   51|     return Candle(
   52|         timestamp=timestamp,
   53|         open=children[0].open,
   54|         high=max(c.high for c in children),
   55|         low=min(c.low for c in children),
   56|         close=children[-1].close,
   57|         volume=float(vol),
   58|         index=index,
   59|     )
STUBS (callees outside this flow - signature + first docstring line only)
- features.calendar_periods:period_start  src/features/calendar_periods.py:166  `def period_start(key, rule: str, calendar=None) -> datetime:`  - Inverse of `period_key`: the canonical bucket-start timestamp for `key` under `rule`
- features.calendar_periods:calendar_key  src/features/calendar_periods.py:118  `def calendar_key(ts: datetime, rule: str) -> tuple[int, int]:`  - The (bucket-defining) calendar key for `ts` under `rule` ∈ {"W1", "MN1"}.
- features.market_calendar:CalendarSpec.wall  src/features/market_calendar.py:52  `def wall(self, utc: datetime) -> datetime:`  - Naive UTC -> naive calendar wall time (day starts at wall 00:00).
TRIVIAL (omitted, <= 4 lines): _hour_grid_start

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
config_layer.crt_engine_v2.Candle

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


============================== PACKET A-0194 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0194 (tier A) - root features.parent_candle:ParentCandleBuilder.parent_candle
- Intended behaviour (spec):
  [features] (authority: CLAUDE.md 4 (no lookahead; schema hash is load-bearing), F-029, F-051, F-061, F-107, F-118)
  - Features must be point-in-time (no future bars); centered swings are known non-PIT (F-051).
  - Canonical vector order/length is pinned by the schema hash; a change requires re-baselining.
  - `atr` is close-relative; price-unit ATR is atr*close. Names must match their values (F-107).
  - Pattern/geometry quantities have ONE producer (candle_math / derived_math); local re-derivations are defects (F-046, F-047).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): ParentCandleBuilder.parent_candle -> ParentCandleBuilder.parent_history [i]
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-075: A real calendar-true HTF parent candle + 3-candle CRT construct (C1/C2/C3) now exists and is wired as a parent-timeframe bias gate, ON by de

CODE (only these functions are under review; STUBS are context only)
### features.parent_candle:ParentCandleBuilder.parent_candle  (src/features/parent_candle.py:105-110)
  105|     def parent_candle(self) -> Optional["Candle"]:
  106|         """The most recently CLOSED parent candle, or None before the first close.
  107| 
  108|         Never the in-progress accumulator — that would be the lookahead leak this module
  109|         exists to avoid. `self._buffer` is intentionally private and unexposed."""
  110|         return self._history[-1] if self._history else None
TRIVIAL (omitted, <= 4 lines): ParentCandleBuilder.parent_history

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

