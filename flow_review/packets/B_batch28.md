
============================== PACKET B-0249 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0249 (tier B) - root research.rc003_distinct_object.driver:run_rc003
- Intended behaviour (spec):
  [research.measurement] (authority: forward_walk.py / metrics.py / trade_lifecycle_engine.py module docstrings; F-022, F-082, F-088)
  - forward_walk receives ONLY bars strictly after the signal entry bar; every supplied bar must have .index > signal.entry_index or ValueError (no lookahead).
  - Tie-break when one bar touches both trailing stop and TP: the stop (SL) wins, unless the stop has already trailed past TP, in which case TP is honoured. Effective tie-break is SL-FIRST (F-088).
  - forward_walk is GROSS geometry; with AdverseFill (SEM-016) a stop gapped through fills at the adverse price (worse than -1R), default behaviour (no AdverseFill) stays bit-identical (F-082).
  - EdgeAggregator computes only measurable fields (win rate, profit factor, expectancy, MFE/MAE, continuation, time-to-failure, drawdown) from Outcomes; it is quarantined research telemetry and must not feed promotion/validation decisions.
  - TradeLifecycleEngine is emit-only: it wraps scanner._simulate (trail_mult=0.5), forward_walk(intrabar_fixed) and six frozen joint states; mismatch between them is state membership, not an error; it does not invent exit semantics.
  - opportunity outcome/rr fields are a DETECTION stream, not realized truth; realized truth is derived via the governing exit (F-022).
  [research.rc003_distinct_object.driver] (authority: src/research/rc003_distinct_object/driver.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - RC-003 driver — executes the frozen pre-registration, nothing more.
  - Every population rule, test, referent, alpha, and stop condition below is fixed by ``docs/research/preregistration-rc003-distinct-object.md``. Nothing here may be tuned after a result is seen; a null is registered, not re-cut.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): seed_from_key -> _duration_to_next_event [i] -> _sha256_file [i]
- Called from: research.rc003_distinct_object.driver:block_bootstrap_prop_diff, research.rc003_distinct_object.driver:run_rc003, research.shape_statistics:_cell, scripts.research.crt_resolver_economic_comparison:compare
KNOWN (already recorded - do NOT re-report these):
- F-081: The Visual CRT trade object (chart-visible pool -> sweep -> F-074 directional displacement) carries NO directional edge on XAUUSD — both pre
- F-083: A sealed measurement contract declared an OOS split and two control benchmarks and its run executed neither — 1 of 8 declared evidence artif
- F-090: A frozen t=0 mother-range inside-close trade (SEM-026) meets its diagnostic holdout gate on XAUUSD M15 and still grants no economic authorit
- F-095: Sealed Sujan nested veto chain (SEM-031 / MC-SUJAN-XAUUSD-M15-V1) is a powered REJECT on XAUUSD M15 — gross ≈0, net negative; SEM-023 never 

CODE (only these functions are under review; STUBS are context only)
### research.rc003_distinct_object.driver:_duration_to_next_event  (src/research/rc003_distinct_object/driver.py:324-332)
  324| def _duration_to_next_event(pop: Populations, i: int, horizon: int = 500) -> Optional[int]:
  325|     """S3 — bars until the next liquidity_sweep or break_of_structure."""
  326|     for k in range(i + 1, min(i + horizon + 1, len(pop.bars))):
  327|         fs = pop.bars[k].feature_states
  328|         if str(fs.get("liquidity_sweep", "NoSweep")) != "NoSweep":
  329|             return k - i
  330|         if str(fs.get("break_of_structure", "NoBreak")) != "NoBreak":
  331|             return k - i
  332|     return None

### research.rc003_distinct_object.driver:_sha256_file  (src/research/rc003_distinct_object/driver.py:85-90)
   85| def _sha256_file(p: Path) -> str:
   86|     h = hashlib.sha256()
   87|     with p.open("rb") as f:
   88|         for chunk in iter(lambda: f.read(1 << 20), b""):
   89|             h.update(chunk)
   90|     return h.hexdigest()
TRIVIAL (omitted, <= 4 lines): seed_from_key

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


============================== PACKET B-0254 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0254 (tier B) - root research.evidence.asymmetry_contract:main
- Intended behaviour (spec):
  [research.measurement] (authority: forward_walk.py / metrics.py / trade_lifecycle_engine.py module docstrings; F-022, F-082, F-088)
  - forward_walk receives ONLY bars strictly after the signal entry bar; every supplied bar must have .index > signal.entry_index or ValueError (no lookahead).
  - Tie-break when one bar touches both trailing stop and TP: the stop (SL) wins, unless the stop has already trailed past TP, in which case TP is honoured. Effective tie-break is SL-FIRST (F-088).
  - forward_walk is GROSS geometry; with AdverseFill (SEM-016) a stop gapped through fills at the adverse price (worse than -1R), default behaviour (no AdverseFill) stays bit-identical (F-082).
  - EdgeAggregator computes only measurable fields (win rate, profit factor, expectancy, MFE/MAE, continuation, time-to-failure, drawdown) from Outcomes; it is quarantined research telemetry and must not feed promotion/validation decisions.
  - TradeLifecycleEngine is emit-only: it wraps scanner._simulate (trail_mult=0.5), forward_walk(intrabar_fixed) and six frozen joint states; mismatch between them is state membership, not an error; it does not invent exit semantics.
  - opportunity outcome/rr fields are a DETECTION stream, not realized truth; realized truth is derived via the governing exit (F-022).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): load_contract -> _schema [i] -> _probes_e0 [i] -> _probes_e1 [i] -> _under -> _fingerprint_probe -> _split_probe -> _probes_e2 [i]
- Called from: research.measurement.mt00:main, research.measurement.mt00:run_mt00

CODE (only these functions are under review; STUBS are context only)
### research.measurement.mt00:load_contract  (src/research/measurement/mt00.py:123-128)
  123| def load_contract(path: Path | str) -> dict:
  124|     p = Path(path)
  125|     try:
  126|         return json.loads(p.read_text(encoding="utf-8"))
  127|     except (OSError, ValueError) as exc:
  128|         raise Mt00Error(f"unreadable contract instance {p}: {exc}") from exc

### research.measurement.mt00:_probes_e0  (src/research/measurement/mt00.py:141-214)
  141| def _probes_e0(doc: Mapping[str, Any], schema: Mapping[str, Any], path: Path) -> list[Probe]:
  142|     out: list[Probe] = []
  143|     props = schema.get("properties", {})
  144| 
  145|     const = (props.get("schema_version") or {}).get("const")
  146|     actual = doc.get("schema_version")
  147|     out.append(Probe(
  148|         "E0-01-SCHEMA-VERSION", "E0", PASS if actual == const else FAIL,
  149|         f"instance schema_version {actual!r} vs frozen const {const!r}", str(actual),
  150|     ))
  151| 
  152|     missing = [k for k in schema.get("required", []) if k not in doc]
  153|     out.append(Probe(
  154|         "E0-02-TOP-LEVEL-REQUIRED", "E0", PASS if not missing else FAIL,
  155|         "all top-level required keys present" if not missing else f"missing: {missing}",
  156|         ",".join(missing),
  157|     ))
  158| 
  159|     surface_gaps: list[str] = []
  160|     for surface in SURFACES:
  161|         body = doc.get(surface)
  162|         if not isinstance(body, Mapping):
  163|             surface_gaps.append(f"{surface}: absent or not an object")
  164|             continue
  165|         for key in (props.get(surface) or {}).get("required", []):
  166|             if key not in body:
  167|                 surface_gaps.append(f"{surface}.{key}")
  168|     out.append(Probe(
  169|         "E0-03-SEVEN-SURFACES-POPULATED", "E0", PASS if not surface_gaps else FAIL,
  170|         "all seven surfaces carry their required fields" if not surface_gaps
  171|         else f"gaps: {surface_gaps}",
  172|         ",".join(surface_gaps),
  173|     ))
  174| 
  175|     admissible = (doc.get("authority") or {}).get("economic_admissible")
  176|     # Charter E0.3: economic_admissible stays false until E-MT-00 PASS. A contract that seals
  177|     # itself admissible BEFORE its run is the defect this clause exists to catch.
  178|     out.append(Probe(
  179|         "E0-04-NOT-PRE-SEALED-ADMISSIBLE", "E0", PASS if admissible is False else FAIL,
  180|         f"authority.economic_admissible={admissible!r} (must be false on a sealed, unrun contract)",
  181|         repr(admissible),
  182|     ))
  183| 
  184|     subs = doc.get("prohibited_substitutions") or []
  185|     covered = {s.get("surface") for s in subs if isinstance(s, Mapping)}
  186|     unclassed = [s.get("surface") for s in subs
  187|                  if isinstance(s, Mapping)
  188|                  and not str(s.get("historical_class", "")).startswith("FC-")]
  189|     if not subs:
  190|         out.append(Probe("E0-05-PROHIBITED-SUBSTITUTIONS", "E0", FAIL,
  191|                          "no prohibited_substitutions declared (charter E0.6)"))
  192|     elif unclassed:
  193|         out.append(Probe("E0-05-PROHIBITED-SUBSTITUTIONS", "E0", FAIL,
  194|                          f"substitution(s) without an FC-* historical_class: {unclassed}",
  195|                          ",".join(str(u) for u in unclassed)))
  196|     else:
  197|         uncovered = sorted(set(SURFACES) - covered)
  198|         out.append(Probe(
  199|             "E0-05-PROHIBITED-SUBSTITUTIONS", "E0",
  200|             PASS if not uncovered else INCONCLUSIVE,
  201|             f"{len(subs)} substitutions covering {sorted(covered)}"
  202|             + ("" if not uncovered else
  203|                f"; no forbid declared for {uncovered} — the charter requires one per surface the "
  204|                f"experiment USES, which this runner cannot determine mechanically"),
  205|             ",".join(uncovered),
  206|         ))
  207| 
  208|     stem_ok = doc.get("contract_id") == path.stem
  209|     out.append(Probe(
  210|         "E0-06-CONTRACT-ID-BINDS-FILE", "E0", PASS if stem_ok else FAIL,
  211|         f"contract_id {doc.get('contract_id')!r} vs filename stem {path.stem!r}",
  212|         str(doc.get("contract_id")),
  213|     ))
  214|     return out

### research.measurement.mt00:_probes_e1  (src/research/measurement/mt00.py:220-323)
  220| def _probes_e1(doc: Mapping[str, Any], path: Path, root: Path) -> list[Probe]:
  221|     out: list[Probe] = []
  222|     arts = doc.get("evidence_artifacts") or {}
  223| 
  224|     declared_self = arts.get("contract_path")
  225|     self_rel = str(path.relative_to(root)).replace("\\", "/") if _under(path, root) else None
  226|     out.append(Probe(
  227|         "E1-01-CONTRACT-SELF-REFERENCE", "E1",
  228|         PASS if declared_self and declared_self == self_rel else FAIL,
  229|         f"evidence_artifacts.contract_path={declared_self!r} vs actual {self_rel!r}",
  230|         str(declared_self),
  231|     ))
  232| 
  233|     # Every declared (non-null) artifact must exist and parse. A null path is an honest
  234|     # "not produced for this experiment" and is reported, never counted as a pass.
  235|     missing: list[str] = []
  236|     unreadable: list[str] = []
  237|     nulls: list[str] = []
  238|     present: list[str] = []
  239|     skipped: list[str] = []
  240|     for key, rel in sorted(arts.items()):
  241|         # `mt00_report_path` is this run's OWN output and `mt01_...` belongs to a separate
  242|         # programme — neither is an input this run can require. Demanding them here made a first
  243|         # run of a contract fail for not having already produced its own report. Their status is
  244|         # reported by E1-06 instead of being folded into an input-resolution pass.
  245|         if key in ("contract_path", "code_commit",
  246|                    "mt00_report_path", "mt01_mutation_coverage_path"):
  247|             continue
  248|         if rel in (None, "", [], {}):
  249|             nulls.append(key)
  250|             continue
  251|         # Not every evidence_artifacts value is a path. `data_snapshot_ids` carries a LIST of
  252|         # `sha256:` content ids — a content address, not a file — and treating it as a missing
  253|         # file would manufacture a failure. Skipped and reported, never silently passed.
  254|         if not isinstance(rel, str) or rel.startswith("sha256:"):
  255|             skipped.append(f"{key} (not a path)")
  256|             continue
  257|         # Some instances record absolute paths; honour them rather than re-rooting.
  258|         target = Path(rel) if Path(rel).is_absolute() else root / rel
  259|         if not target.is_file():
  260|             missing.append(f"{key}={rel}")
  261|             continue
  262|         if target.suffix == ".json":
  263|             try:
  264|                 json.loads(target.read_text(encoding="utf-8"))
  265|             except (OSError, ValueError):
  266|                 unreadable.append(f"{key}={rel}")
  267|                 continue
  268|         present.append(key)
  269| 
  270|     if missing or unreadable:
  271|         out.append(Probe(
  272|             "E1-02-DECLARED-ARTIFACTS-RESOLVE", "E1", FAIL,
  273|             f"declared but absent: {missing}; declared but unparseable: {unreadable}",
  274|             ",".join(missing + unreadable),
  275|         ))
  276|     else:
  277|         out.append(Probe(
  278|             "E1-02-DECLARED-ARTIFACTS-RESOLVE", "E1", PASS,
  279|             f"{len(present)} declared artifacts resolve and parse; {len(nulls)} declared null "
  280|             f"({nulls}); {len(skipped)} non-path ({skipped})", ",".join(present),
  281|         ))
  282| 
  283|     fp_rel = arts.get("population_fingerprint_path")
  284|     fp_probe = _fingerprint_probe(root, fp_rel, doc)
  285|     out.append(fp_probe)
  286| 
  287|     # Whether the digest actually MIXED every key it names is a property of the producer, not of
  288|     # the artifact — the fingerprint records a list and a hash, and the two cannot be reconciled
  289|     # without re-deriving the population. Kept as its own probe so the limit is stated, never
  290|     # absorbed into E1-03's pass. (Observed while building this runner: at least one producer
  291|     # declares 7 inputs and mixes 4 of them — the three constant-per-run identifiers are named but
  292|     # not hashed, so two different corpora could collide. Recorded, not adjudicated here.)
  293|     out.append(Probe(
  294|         "E1-05-FINGERPRINT-DIGEST-COMPOSITION", "E1", INCONCLUSIVE,
  295|         "the fingerprint's key LIST is checked against the contract (E1-03); whether the digest "
  296|         "mixed each of those keys is not verifiable from the artifact and needs re-derivation",
  297|         str(fp_probe.witness),
  298|     ))
  299| 
  300|     # Report the two trust-report paths explicitly rather than letting their absence vanish.
  301|     trust = doc.get("trust_status") or {}
  302|     mt01_rel = arts.get("mt01_mutation_coverage_path")
  303|     mt01_here = bool(mt01_rel) and (root / str(mt01_rel)).is_file()
  304|     mt01_claim = trust.get("mt01_matrix_coverage")
  305|     if mt01_claim == "UNRUN":
  306|         # Honest: nothing claims coverage, so a missing report is consistent, not a gap.
  307|         out.append(Probe(
  308|             "E1-06-TRUST-REPORTS", "E1", PASS,
  309|             f"mt01_matrix_coverage={mt01_claim!r} and the coverage report is "
  310|             f"{'present' if mt01_here else 'absent'} — consistent either way while UNRUN",
  311|             str(mt01_rel),
  312|         ))
  313|     else:
  314|         out.append(Probe(
  315|             "E1-06-TRUST-REPORTS", "E1", PASS if mt01_here else FAIL,
  316|             f"mt01_matrix_coverage={mt01_claim!r} claims coverage; its report is "
  317|             f"{'present' if mt01_here else 'ABSENT — declared-but-unexecuted (F-083)'}",
  318|             str(mt01_rel),
  319|         ))
  320| 
  321|     split_rel = arts.get("split_manifest_path")
  322|     out.append(_split_probe(root, split_rel, doc))
  323|     return out

### research.measurement.mt00:_under  (src/research/measurement/mt00.py:368-373)
  368| def _under(p: Path, root: Path) -> bool:
  369|     try:
  370|         p.relative_to(root)
  371|         return True
  372|     except ValueError:
  373|         return False

### research.measurement.mt00:_fingerprint_probe  (src/research/measurement/mt00.py:376-420)
  376| def _fingerprint_probe(root: Path, rel: Optional[str], doc: Mapping[str, Any]) -> Probe:
  377|     """The population fingerprint must exist and hash over the contract's DECLARED unit keys.
  378| 
  379|     Charter E1: it is what stops a detection stream silently replacing trade units
  380|     (`FC-POP-DETECTION-AS-TRADE`).
  381|     """
  382|     if not rel:
  383|         return Probe("E1-03-POPULATION-FINGERPRINT", "E1", FAIL,
  384|                      "population_fingerprint_path is required by the frozen schema but is null")
  385|     target = root / str(rel)
  386|     if not target.is_file():
  387|         return Probe("E1-03-POPULATION-FINGERPRINT", "E1", FAIL,
  388|                      f"declared fingerprint absent: {rel}", str(rel))
  389|     try:
  390|         fp = json.loads(target.read_text(encoding="utf-8"))
  391|     except (OSError, ValueError) as exc:
  392|         return Probe("E1-03-POPULATION-FINGERPRINT", "E1", FAIL,
  393|                      f"fingerprint unreadable: {exc}", str(rel))
  394| 
  395|     digest = fp.get("sha256") if isinstance(fp, Mapping) else None
  396|     if not (isinstance(digest, str) and len(digest) == 64):
  397|         return Probe("E1-03-POPULATION-FINGERPRINT", "E1", FAIL,
  398|                      "fingerprint carries no sha256 digest over the unit keys", str(rel))
  399| 
  400|     declared_keys = list((doc.get("population") or {}).get("population_hash_inputs") or [])
  401|     # The artifact names its key list with the schema's own field name; `keys`/`fields` are
  402|     # tolerated aliases so a differently-shaped producer is compared rather than waved through.
  403|     recorded_keys = list(
  404|         fp.get("population_hash_inputs") or fp.get("keys") or fp.get("fields") or []
  405|     )
  406|     if not recorded_keys:
  407|         return Probe(
  408|             "E1-03-POPULATION-FINGERPRINT", "E1", INCONCLUSIVE,
  409|             "fingerprint carries a digest but does not record WHICH keys it hashed, so it cannot "
  410|             "be compared to population_hash_inputs", digest,
  411|         )
  412|     if sorted(recorded_keys) != sorted(declared_keys):
  413|         return Probe(
  414|             "E1-03-POPULATION-FINGERPRINT", "E1", FAIL,
  415|             f"fingerprint declares {sorted(recorded_keys)} but the contract declares "
  416|             f"{sorted(declared_keys)}", digest,
  417|         )
  418|     return Probe("E1-03-POPULATION-FINGERPRINT", "E1", PASS,
  419|                  f"fingerprint key list matches the contract's population_hash_inputs "
  420|                  f"{sorted(declared_keys)}", digest)

### research.measurement.mt00:_split_probe  (src/research/measurement/mt00.py:423-447)
  423| def _split_probe(root: Path, rel: Optional[str], doc: Mapping[str, Any]) -> Probe:
  424|     """The split manifest must exist when a split is declared, and must not be empty."""
  425|     splits = doc.get("splits") or {}
  426|     scheme = splits.get("scheme")
  427|     if not rel:
  428|         return Probe(
  429|             "E1-04-SPLIT-MANIFEST", "E1", FAIL,
  430|             f"splits.scheme={scheme!r} is declared but split_manifest_path is null — an OOS split "
  431|             f"that produces no manifest is the F-083 declared-but-unexecuted class",
  432|             str(scheme),
  433|         )
  434|     target = root / str(rel)
  435|     if not target.is_file():
  436|         return Probe("E1-04-SPLIT-MANIFEST", "E1", FAIL,
  437|                      f"declared split manifest absent: {rel}", str(rel))
  438|     try:
  439|         body = json.loads(target.read_text(encoding="utf-8"))
  440|     except (OSError, ValueError) as exc:
  441|         return Probe("E1-04-SPLIT-MANIFEST", "E1", FAIL,
  442|                      f"split manifest unreadable: {exc}", str(rel))
  443|     if not body:
  444|         return Probe("E1-04-SPLIT-MANIFEST", "E1", FAIL,
  445|                      "split manifest is empty", str(rel))
  446|     return Probe("E1-04-SPLIT-MANIFEST", "E1", PASS,
  447|                  f"scheme={scheme!r}, manifest carries {len(body)} field(s)", str(rel))

### research.measurement.mt00:_probes_e2  (src/research/measurement/mt00.py:453-531)
  453| def _probes_e2(doc: Mapping[str, Any], root: Path) -> list[Probe]:
  454|     out: list[Probe] = []
  455|     ident = doc.get("pipeline_identity") or {}
  456| 
  457|     in_path = [str(m) for m in ident.get("modules_in_path") or []]
  458|     absent = [m for m in in_path if not (root / m).is_file()]
  459|     out.append(Probe(
  460|         "E2-01-DECLARED-MODULES-EXIST", "E2", PASS if in_path and not absent else FAIL,
  461|         "every module_in_path is on disk" if in_path and not absent
  462|         else (f"declared modules absent: {absent}" if in_path else "modules_in_path is empty"),
  463|         ",".join(absent),
  464|     ))
  465| 
  466|     # The out-of-path declaration is load-bearing: it is how a contract says "the spine did NOT run
  467|     # here". But `out of path` is claimed in two different senses, and conflating them manufactures
  468|     # defects (§6.8 `different != wrong`):
  469|     #   * STRUCTURAL  - "src/execution/loop.py": the module is not reached at all. Grep-decidable.
  470|     #   * BEHAVIOURAL - "src/config_layer/rr/rr_fusion.py (enabled false)": the module IS imported
  471|     #                   and is inert by configuration. engine_runner.py:46 really does import it,
  472|     #                   and that is not a violation of this declaration.
  473|     # Only the structural form is adjudicated. A qualified or glob entry returns INCONCLUSIVE with
  474|     # its reason rather than a FAIL this runner cannot justify.
  475|     out_of_path = [str(m) for m in ident.get("modules_explicitly_out_of_path") or []]
  476|     structural = [m for m in out_of_path if "(" not in m and "*" not in m]
  477|     undecidable = [m for m in out_of_path if m not in structural]
  478| 
  479|     leaks: list[str] = []
  480|     for module in in_path:
  481|         f = root / module
  482|         if not f.is_file():
  483|             continue
  484|         try:
  485|             src = f.read_text(encoding="utf-8", errors="replace")
  486|         except OSError:
  487|             continue
  488|         # A TYPE_CHECKING-guarded import is not a runtime path (research/contracts.py imports
  489|         # crt_engine_v2 that way purely for a type annotation). Strip those blocks first.
  490|         runtime_src = _strip_type_checking(src)
  491|         for banned in structural:
  492|             dotted = _dotted_module(banned)
  493|             if not dotted:
  494|                 continue
  495|             # Match the FULL dotted path, never the bare stem: `research/mother_range/driver.py`
  496|             # and `research/evidence/driver.py` share the stem `driver`, and stem-matching reported
  497|             # the second as a violation of a declaration about the first.
  498|             if (f"import {dotted}" in runtime_src or f"from {dotted} import" in runtime_src):
  499|                 leaks.append(f"{module} imports {banned}")
  500| 
  501|     if leaks:
  502|         outcome, detail = FAIL, f"declared-out-of-path modules reached at runtime: {leaks}"
  503|     elif undecidable:
  504|         outcome, detail = INCONCLUSIVE, (
  505|             f"{len(structural)} structural out-of-path declarations hold; {len(undecidable)} are "
  506|             f"qualified or glob-shaped and assert BEHAVIOURAL inertness, which an import scan "
  507|             f"cannot decide: {undecidable}"
  508|         )
  509|     else:
  510|         outcome, detail = PASS, "no module_in_path imports a module declared explicitly out of path"
  511|     out.append(Probe("E2-02-OUT-OF-PATH-NOT-IMPORTED", "E2", outcome, detail, ";".join(leaks)))
  512| 
  513|     level = ident.get("dataset_integrity_level")
  514|     out.append(Probe(
  515|         "E2-03-DATASET-INTEGRITY-DECLARED", "E2",
  516|         PASS if level else FAIL,
  517|         f"pipeline_identity.dataset_integrity_level={level!r}", str(level),
  518|     ))
  519| 
  520|     # The charter's §5 "not minimum evidence" list forbids passing on a narrative. Whether the
  521|     # metric gate actually consumed only declared metrics is a property of the RUN, not of the
  522|     # contract text, and this runner reads artifacts rather than re-executing the experiment.
  523|     banned = list((doc.get("metrics") or {}).get("forbidden_metric_substitutions") or [])
  524|     out.append(Probe(
  525|         "E2-04-METRIC-GATE-TRACE", "E2", INCONCLUSIVE,
  526|         f"{len(banned)} forbidden metric substitutions are declared; confirming the success gate "
  527|         f"consumed only declared metrics requires re-executing the experiment under trace, which "
  528|         f"this clean-path runner does not do",
  529|         ",".join(str(b) for b in banned[:3]),
  530|     ))
  531|     return out
STUBS (callees outside this flow - signature + first docstring line only)
- research.measurement.mt00:_strip_type_checking  src/research/measurement/mt00.py:340  `def _strip_type_checking(src: str) -> str:`  - Drop `if TYPE_CHECKING:` blocks — their imports never execute at runtime.
- research.measurement.mt00:_dotted_module  src/research/measurement/mt00.py:326  `def _dotted_module(rel_path: str) -> str:`  - `src/research/mother_range/driver.py` -> `research.mother_range.driver`.
TRIVIAL (omitted, <= 4 lines): _schema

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


============================== PACKET B-0255 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0255 (tier B) - root research.evidence.asymmetry_contract:main
- Intended behaviour (spec):
  [research.measurement] (authority: forward_walk.py / metrics.py / trade_lifecycle_engine.py module docstrings; F-022, F-082, F-088)
  - forward_walk receives ONLY bars strictly after the signal entry bar; every supplied bar must have .index > signal.entry_index or ValueError (no lookahead).
  - Tie-break when one bar touches both trailing stop and TP: the stop (SL) wins, unless the stop has already trailed past TP, in which case TP is honoured. Effective tie-break is SL-FIRST (F-088).
  - forward_walk is GROSS geometry; with AdverseFill (SEM-016) a stop gapped through fills at the adverse price (worse than -1R), default behaviour (no AdverseFill) stays bit-identical (F-082).
  - EdgeAggregator computes only measurable fields (win rate, profit factor, expectancy, MFE/MAE, continuation, time-to-failure, drawdown) from Outcomes; it is quarantined research telemetry and must not feed promotion/validation decisions.
  - TradeLifecycleEngine is emit-only: it wraps scanner._simulate (trail_mult=0.5), forward_walk(intrabar_fixed) and six frozen joint states; mismatch between them is state membership, not an error; it does not invent exit semantics.
  - opportunity outcome/rr fields are a DETECTION stream, not realized truth; realized truth is derived via the governing exit (F-022).
  [research.evidence.run_close_out] (authority: src/research/evidence/run_close_out.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - run_close_out.py — the shared close-out every sealed-contract experiment runs.
  - Named `run_close_out`, NOT `provenance`: `research/provenance.py` already exists and stamps a different thing (truth-standard / cost-model / production-config versions onto an edge_report). Two `provenance` modules one package apart is the name-collision class this repo has been bitten by before (F-063), so the ambiguity is avoided rather than documented.
  - Replaces the identical placeholder tail that all four `research/evidence/*` modules carried:
  - (out_dir / "mt00.json").write_text(json.dumps({"status": "UNRUN", ...}))
  - That wrote the file the contract declares as `mt00_report_path` and put `UNRUN` inside it. The artifact existed, was git-tracked, and proved nothing — a declared measurement was indistinguishable from an executed one (F-056 / F-079 / F-083 / F-085 silent-gap class, found 2026-08-26 by the research-provenance audit).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _strip_type_checking -> _dotted_module [i] -> _verdict [i] -> write_report [i] -> _corpus_from_inclusion_rule [i] -> seal_verdict [i]
- Called from: research.evidence.run_close_out:finalize_run, research.measurement.mt00:_probes_e2, research.measurement.mt00:main, research.measurement.mt00:run_mt00

CODE (only these functions are under review; STUBS are context only)
### research.measurement.mt00:_strip_type_checking  (src/research/measurement/mt00.py:340-365)
  340| def _strip_type_checking(src: str) -> str:
  341|     """Drop `if TYPE_CHECKING:` blocks — their imports never execute at runtime.
  342| 
  343|     Indentation-based, matching how the repo actually writes them. A file that does not use the
  344|     guard is returned unchanged.
  345|     """
  346|     if "TYPE_CHECKING" not in src:
  347|         return src
  348|     kept: list[str] = []
  349|     skipping_indent: Optional[int] = None
  350|     for line in src.splitlines():
  351|         stripped = line.strip()
  352|         if skipping_indent is not None:
  353|             indent = len(line) - len(line.lstrip())
  354|             if stripped and indent <= skipping_indent:
  355|                 skipping_indent = None
  356|             else:
  357|                 continue
  358|         # Strip a trailing comment first — `if TYPE_CHECKING:  # avoid the heavy import` does not
  359|         # end with ':' and was missed, which is exactly how research/contracts.py was misread.
  360|         code = stripped.split("#", 1)[0].rstrip()
  361|         if code.startswith("if TYPE_CHECKING") and code.endswith(":"):
  362|             skipping_indent = len(line) - len(line.lstrip())
  363|             continue
  364|         kept.append(line)
  365|     return "\n".join(kept)

### research.measurement.mt00:_dotted_module  (src/research/measurement/mt00.py:326-337)
  326| def _dotted_module(rel_path: str) -> str:
  327|     """`src/research/mother_range/driver.py` -> `research.mother_range.driver`.
  328| 
  329|     Returns "" for anything that is not a single importable module under `src/`.
  330|     """
  331|     p = rel_path.strip()
  332|     if not p.endswith(".py"):
  333|         return ""
  334|     parts = Path(p).with_suffix("").parts
  335|     if parts and parts[0] == "src":
  336|         parts = parts[1:]
  337|     return ".".join(parts) if parts else ""

### research.measurement.mt00:_verdict  (src/research/measurement/mt00.py:112-120)
  112| def _verdict(probes: list[Probe]) -> str:
  113|     """FAIL beats INCONCLUSIVE beats PASS. An empty probe set is never a pass."""
  114|     if not probes:
  115|         return V_FAIL
  116|     if any(p.outcome == FAIL for p in probes):
  117|         return V_FAIL
  118|     if any(p.outcome == INCONCLUSIVE for p in probes):
  119|         return V_PARTIAL
  120|     return V_PASS

### research.evidence.run_close_out:_corpus_from_inclusion_rule  (src/research/evidence/run_close_out.py:66-74)
   66| def _corpus_from_inclusion_rule(rule: str) -> str:
   67|     """Pull the declared corpus path out of the contract's inclusion_rule prose.
   68| 
   69|     The contracts name their corpus inline ("MEASUREMENT CORPUS = data/mt5/XAUUSD_M15.csv ONLY").
   70|     Returns "unknown" when no path is stated — never a guessed default, since `data_source` is a
   71|     required manifest field precisely so it cannot be assumed.
   72|     """
   73|     m = re.search(r"(data/[\w/\-]+\.csv)", rule or "")
   74|     return m.group(1) if m else "unknown"

### research.measurement.mt00:seal_verdict  (src/research/measurement/mt00.py:549-555)
  549| def seal_verdict(mt00: str, mt01_matrix_coverage: str) -> bool:
  550|     """The charter's E4 seal. Returns whether economic claims are admissible.
  551| 
  552|     Deliberately a pure function of both clauses: mt00 PASS alone can never open the gate, so no
  553|     caller can reach admissibility by running this module. Repo-wide mt01 coverage is 0/27.
  554|     """
  555|     return mt00 == V_PASS and mt01_matrix_coverage == "COMPLETE"
TRIVIAL (omitted, <= 4 lines): write_report

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.as_dict[10], ?.search[4]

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


============================== PACKET B-0259 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0259 (tier B) - root research.model_runners.runner:run_model
- Intended behaviour (spec):
  [research.model_runners.adapters] (authority: src/research/model_runners/adapters.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Model adapters — call production engines only.
  [research.model_runners.adapters.crt_structure_rule_score] (authority: src/research/model_runners/adapters/crt_structure_rule_score.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Fusion CRT scorer adapter — engines.crt_engine.compute → compute_scores.
  [research.model_runners.adapters.decision] (authority: src/research/model_runners/adapters/decision.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Stage-4 approval adapter (A4) — fusion evidence -> DecisionEngine.evaluate.
  - Closes the largest observability hole in the harness: ``fusion_compute`` deliberately stops BEFORE Stage 4, so the actual approve/reject decision — the thing the whole spine exists to produce — had no offline surface.
  - Call shape is copied from the live spine (``core/engine_runner.py:1011-1050``):
  - p_win = gaussian engine score <- MIAR-flagged drift, see below feature_cluster_similarity = {valid: zone.passed, score: zone.score} fusion = {candle_polarity, weak_component: 1 - fusion.final_score} score = fusion final_score
  - TWO DECLARED DIVERGENCES from the live call (both recorded in artifact_info, neither silent):
  [research.model_runners.adapters.dual_engine] (authority: src/research/model_runners/adapters/dual_engine.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Stage-1 dual-engine adapters: regime / trap / breakout (A1-A3).
  - These three wrap the module-level functions in ``core.engine_runner`` (``detect_regime``, ``trap_engine``, ``breakout_engine``) that the live spine calls at :839 and :953-954. All three read ``engine_runner.dual_engine``.
  - STRICTNESS NOTE (deliberate divergence from the wrapped engines) --------------------------------------------------------------- The production functions read features with ``features.get(name)`` wrapped in ``_safe_float(..., 0.0)`` — a **missing feature silently becomes 0.0**, which would make an offline observation quietly wrong rather than loudly broken. These adapters therefore require their input keys STRICTLY before delegating. The engines' own config reads are already strict (``_cfg_require``).
  - This is observation only: the wrapped functions are called unmodified, so the numbers are the production numbers. Authority: research only (CLAUDE.md §6.5).
  [research.model_runners.adapters.feature_cluster_similarity] (authority: src/research/model_runners/adapters/feature_cluster_similarity.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Production ZoneGate cluster scorer adapter.
  [research.model_runners.adapters.fusion_compute] (authority: src/research/model_runners/adapters/fusion_compute.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Compose four live engines → FusionEngine.compute (no DecisionEngine).
  [research.model_runners.adapters.gaussian] (authority: src/research/model_runners/adapters/gaussian.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Live EmaMomentumKernel adapter (spine gaussian slot).
  [research.model_runners.adapters.rr_polarity] (authority: src/research/model_runners/adapters/rr_polarity.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Live CandleCommitment (candle polarity) adapter.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): build_adapter -> RRPolarityAdapter.__init__ -> build_dual_adapter -> DecisionAdapter.__init__ -> FusionComputeAdapter.__init__ -> GaussianAdapter.__init__ -> CrtScoreAdapter.__init__ -> ZoneGateAdapter.__init__
- Called from: research.model_runners.adapters.execution_plan:ExecutionPlanAdapter.__init__, research.model_runners.runner:run_model
KNOWN (already recorded - do NOT re-report these):
- F-041: ZoneGate runtime scores through `models/zone_registry.json` (8 zones, HARD gate); stored zone labels ~98% SL-hit are an F-022 labeling ARTIF
- F-054: Bottom-up feature-DAG certification: L0→L2 frontier PROMOTED with mechanical transitive invalidation; B2A conditionality resolved; B2B STOPP

CODE (only these functions are under review; STUBS are context only)
### research.model_runners.adapters:build_adapter  (src/research/model_runners/adapters/__init__.py:21-159)
   21| def build_adapter(
   22|     model_id: str,
   23|     *,
   24|     prod_config: dict[str, Any],
   25|     instrument: str,
   26|     repo_root: Path,
   27|     artifact: Path | None = None,
   28|     emit: str | None = None,
   29|     ohlcv_csv: Path | None = None,
   30| ) -> ModelAdapter:
   31|     contract = get_contract(model_id)
   32|     if not contract.runnable:
   33|         raise RuntimeError(
   34|             f"model_id={model_id!r} is catalogued but not runnable "
   35|             f"({contract.audit_status}): {contract.description}"
   36|         )
   37| 
   38|     if model_id == "candle_commitment":
   39|         from research.model_runners.adapters.rr_polarity import RRPolarityAdapter
   40| 
   41|         return RRPolarityAdapter(contract=contract, prod_config=prod_config)
   42|     if model_id in ("regime", "trap", "breakout"):
   43|         from research.model_runners.adapters.dual_engine import build_dual_adapter
   44| 
   45|         return build_dual_adapter(
   46|             model_id, contract=contract, prod_config=prod_config
   47|         )
   48|     if model_id == "decision":
   49|         from research.model_runners.adapters.decision import DecisionAdapter
   50| 
   51|         return DecisionAdapter(
   52|             contract=contract,
   53|             prod_config=prod_config,
   54|             instrument=instrument,
   55|             repo_root=repo_root,
   56|         )
   57|     if model_id == "execution_plan":
   58|         from research.model_runners.adapters.execution_plan import (
   59|             ExecutionPlanAdapter,
   60|         )
   61| 
   62|         return ExecutionPlanAdapter(
   63|             contract=contract,
   64|             prod_config=prod_config,
   65|             instrument=instrument,
   66|             repo_root=repo_root,
   67|         )
   68|     if model_id == "ema_momentum_kernel":
   69|         from research.model_runners.adapters.gaussian import GaussianAdapter
   70| 
   71|         return GaussianAdapter(
   72|             contract=contract, prod_config=prod_config, instrument=instrument
   73|         )
   74|     if model_id == "feature_cluster_similarity":
   75|         from research.model_runners.adapters.feature_cluster_similarity import ZoneGateAdapter
   76| 
   77|         return ZoneGateAdapter(
   78|             contract=contract, prod_config=prod_config, repo_root=repo_root
   79|         )
   80|     if model_id == "crt_structure_rule_score":
   81|         from research.model_runners.adapters.crt_structure_rule_score import CrtScoreAdapter
   82| 
   83|         return CrtScoreAdapter(contract=contract, prod_config=prod_config)
   84|     if model_id == "fusion_compute":
   85|         from research.model_runners.adapters.fusion_compute import FusionComputeAdapter
   86| 
   87|         return FusionComputeAdapter(
   88|             contract=contract,
   89|             prod_config=prod_config,
   90|             instrument=instrument,
   91|             repo_root=repo_root,
   92|         )
   93|     if model_id == "bitnet":
   94|         from research.model_runners.adapters.bitnet import BitNetAdapter
   95| 
   96|         return BitNetAdapter(contract=contract, prod_config=prod_config)
   97|     if model_id == "tradenet":
   98|         if artifact is None:
   99|             raise ValueError("tradenet requires --artifact")
  100|         from research.model_runners.adapters.tradenet import TradeNetAdapter
  101| 
  102|         return TradeNetAdapter(
  103|             contract=contract,
  104|             prod_config=prod_config,
  105|             artifact=artifact,
  106|             instrument=instrument,
  107|         )
  108|     if model_id == "rr_trained":
  109|         if artifact is None:
  110|             raise ValueError("rr_trained requires --artifact")
  111|         from research.model_runners.adapters.rr_trained import RRTrainedAdapter
  112| 
  113|         return RRTrainedAdapter(
  114|             contract=contract, prod_config=prod_config, artifact=artifact
  115|         )
  116|     if model_id == "crt_state_machine":
  117|         if ohlcv_csv is None:
  118|             raise ValueError("crt_state_machine requires ohlcv_csv path")
  119|         if emit is None:
  120|             raise ValueError("crt_state_machine requires --emit events|all")
  121|         from research.model_runners.adapters.crt_state_machine import (
  122|             CrtStateMachineAdapter,
  123|         )
  124| 
  125|         return CrtStateMachineAdapter(
  126|             contract=contract,
  127|             prod_config=prod_config,
  128|             instrument=instrument,
  129|             ohlcv_csv=ohlcv_csv,
  130|             emit=emit,
  131|         )
  132|     if model_id == "nb_outcome_classifier":
  133|         if artifact is None:
  134|             raise ValueError(
  135|                 "nb_outcome_classifier requires --artifact (trained GaussianNB json under models/)"
  136|             )
  137|         from research.model_runners.adapters.gaussian_ml import GaussianMLAdapter
  138| 
  139|         return GaussianMLAdapter(
  140|             contract=contract,
  141|             prod_config=prod_config,
  142|             artifact=artifact,
  143|             instrument=instrument,
  144|             repo_root=repo_root,
  145|         )
  146|     if model_id == "envelope":
  147|         if artifact is None:
  148|             raise ValueError(
  149|                 "envelope requires --artifact (bundle dir or envelope_bundle.json)"
  150|             )
  151|         from research.model_runners.adapters.envelope_net import EnvelopeNetAdapter
  152| 
  153|         return EnvelopeNetAdapter(
  154|             contract=contract,
  155|             prod_config=prod_config,
  156|             artifact=artifact,
  157|             repo_root=repo_root,
  158|         )
  159|     raise KeyError(f"no adapter for model_id={model_id!r}")

### research.model_runners.adapters.rr_polarity:RRPolarityAdapter.__init__  (src/research/model_runners/adapters/rr_polarity.py:12-20)
   12|     def __init__(self, *, contract: ModelContract, prod_config: dict[str, Any]):
   13|         self.contract = contract
   14|         # CandleCommitment scoring uses high/low/close only; no production scoring section.
   15|         # Pass empty config — engine min_rr is unused for polarity math.
   16|         self._engine = CandleCommitment({})
   17|         self.config_sections_read: list[str] = []
   18|         self.config_keys_read: list[str] = []
   19|         self.artifact_info: dict[str, Any] | None = None
   20|         _ = prod_config  # config not required for polarity path

### research.model_runners.adapters.dual_engine:build_dual_adapter  (src/research/model_runners/adapters/dual_engine.py:156-169)
  156| def build_dual_adapter(
  157|     model_id: str, *, contract: ModelContract, prod_config: dict[str, Any]
  158| ) -> _DualEngineAdapterBase:
  159|     table: dict[str, type[_DualEngineAdapterBase]] = {
  160|         "regime": RegimeAdapter,
  161|         "trap": TrapAdapter,
  162|         "breakout": BreakoutAdapter,
  163|     }
  164|     if model_id not in table:
  165|         raise KeyError(
  166|             f"build_dual_adapter: unknown model_id={model_id!r}; "
  167|             f"known={sorted(table)}"
  168|         )
  169|     return table[model_id](contract=contract, prod_config=prod_config)

### research.model_runners.adapters.decision:DecisionAdapter.__init__  (src/research/model_runners/adapters/decision.py:55-105)
   55|     def __init__(
   56|         self,
   57|         *,
   58|         contract: ModelContract,
   59|         prod_config: dict[str, Any],
   60|         instrument: str,
   61|         repo_root: Path,
   62|     ):
   63|         self.contract = contract
   64|         de = require_section(prod_config, "decision_engine")
   65|         for key in _REQUIRED_DECISION_KEYS:
   66|             require_key(de, key, path="decision_engine")
   67|         self._decision_cfg = dict(de)
   68|         self._engine = DecisionEngine(config=self._decision_cfg)
   69| 
   70|         # Upstream evidence: the same four live engines fusion_compute composes.
   71|         self._fusion = FusionComputeAdapter(
   72|             contract=get_contract("fusion_compute"),
   73|             prod_config=prod_config,
   74|             instrument=instrument,
   75|             repo_root=repo_root,
   76|         )
   77| 
   78|         sections = sorted(set(self._fusion.config_sections_read) | {"decision_engine"})
   79|         keys = list(self._fusion.config_keys_read) + [
   80|             f"decision_engine.{k}" for k in _REQUIRED_DECISION_KEYS
   81|         ]
   82|         self.config_sections_read = sections
   83|         self.config_keys_read = keys
   84|         self.artifact_info = {
   85|             "path": None,
   86|             "serve": "core.decision_engine.DecisionEngine.evaluate",
   87|             "composes": "fusion_compute -> DecisionEngine.evaluate",
   88|             "adaptive_thresholds_applied": False,
   89|             "adaptive_thresholds_note": (
   90|                 "live merges AcceptanceController.get_thresholds() over config; "
   91|                 "omitted offline because that controller is stateful/path-dependent"
   92|             ),
   93|             "p_win_source": "engine_results.ema_momentum_kernel.score",
   94|             "p_win_note": (
   95|                 "MIAR-flagged drift: a Gaussian conformity SCORE is fed where a "
   96|                 "calibrated PROBABILITY is expected. Reproduced faithfully so the "
   97|                 "drift is measurable."
   98|             ),
   99|             "rr_threshold_read": False,
  100|             "rr_threshold_note": "F-048: economic RR owned by ultron_risk_gate.min_rr_ratio",
  101|             "decision_thresholds": {
  102|                 k: self._decision_cfg[k] for k in _REQUIRED_DECISION_KEYS
  103|             },
  104|             "fusion_artifact": self._fusion.artifact_info,
  105|         }

### research.model_runners.adapters.fusion_compute:FusionComputeAdapter.__init__  (src/research/model_runners/adapters/fusion_compute.py:18-135)
   18|     def __init__(
   19|         self,
   20|         *,
   21|         contract: ModelContract,
   22|         prod_config: dict[str, Any],
   23|         instrument: str,
   24|         repo_root: Path,
   25|     ):
   26|         self.contract = contract
   27|         fe = require_section(prod_config, "fusion_engine")
   28|         # Build FusionConfig with production weights only (no dataclass default reliance).
   29|         cfg = FusionConfig(
   30|             weight_crt=float(require_key(fe, "weight_crt", path="fusion_engine")),
   31|             weight_ema_momentum_kernel=float(
   32|                 require_key(fe, "weight_ema_momentum_kernel", path="fusion_engine")
   33|             ),
   34|             weight_feature_cluster_similarity=float(
   35|                 require_key(fe, "weight_feature_cluster_similarity", path="fusion_engine")
   36|             ),
   37|             weight_candle_commitment=float(require_key(fe, "weight_candle_commitment", path="fusion_engine")),
   38|             weight_strategy_consensus=float(
   39|                 require_key(fe, "weight_strategy_consensus", path="fusion_engine")
   40|             ),
   41|             regime_fusion_weights=dict(
   42|                 require_key(fe, "regime_fusion_weights", path="fusion_engine")
   43|             ),
   44|             gaussian_weight=float(
   45|                 require_key(fe, "gaussian_weight", path="fusion_engine")
   46|             ),
   47|             neural_weight=float(require_key(fe, "neural_weight", path="fusion_engine")),
   48|             llm_weight=float(require_key(fe, "llm_weight", path="fusion_engine")),
   49|             llm_lower_band=float(
   50|                 require_key(fe, "llm_lower_band", path="fusion_engine")
   51|             ),
   52|             llm_upper_band=float(
   53|                 require_key(fe, "llm_upper_band", path="fusion_engine")
   54|             ),
   55|             enable_llm=bool(require_key(fe, "enable_llm", path="fusion_engine")),
   56|             tier_full=float(require_key(fe, "tier_full", path="fusion_engine")),
   57|             tier_half=float(require_key(fe, "tier_half", path="fusion_engine")),
   58|             tier_quarter=float(require_key(fe, "tier_quarter", path="fusion_engine")),
   59|             conflict_resolution_policy=str(
   60|                 require_key(fe, "conflict_resolution_policy", path="fusion_engine")
   61|             ),
   62|             min_consensus_signals=int(
   63|                 require_key(fe, "min_consensus_signals", path="fusion_engine")
   64|             ),
   65|             min_consensus_agreement=float(
   66|                 require_key(fe, "min_consensus_agreement", path="fusion_engine")
   67|             ),
   68|         )
   69|         # compute() does not call gaussian_adapter; still required by constructor.
   70|         live_g = LiveGaussian(
   71|             contract=get_contract("ema_momentum_kernel"),
   72|             prod_config=prod_config,
   73|             instrument=instrument,
   74|         )
   75|         self._fusion = FusionEngine(
   76|             # R5: public accessor, not `live_g._engine` private reach.
   77|             gaussian_adapter=GaussianAdapter(live_g.engine),
   78|             neural_fn=None,
   79|             llm_fn=None,
   80|             config=cfg,
   81|         )
   82|         self._crt = CrtScoreAdapter(
   83|             contract=get_contract("crt_structure_rule_score"), prod_config=prod_config
   84|         )
   85|         self._gauss = live_g
   86|         self._zone = ZoneGateAdapter(
   87|             contract=get_contract("feature_cluster_similarity"),
   88|             prod_config=prod_config,
   89|             repo_root=repo_root,
   90|         )
   91|         self._rr = RRPolarityAdapter(
   92|             contract=get_contract("candle_commitment"), prod_config=prod_config
   93|         )
   94| 
   95|         sections = set()
   96|         keys: list[str] = []
   97|         for ad in (self._crt, self._gauss, self._zone, self._rr):
   98|             sections.update(ad.config_sections_read)
   99|             keys.extend(ad.config_keys_read)
  100|         sections.add("fusion_engine")
  101|         keys.extend(
  102|             [
  103|                 "fusion_engine.weight_crt",
  104|                 "fusion_engine.weight_ema_momentum_kernel",
  105|                 "fusion_engine.weight_feature_cluster_similarity",
  106|                 "fusion_engine.weight_candle_commitment",
  107|                 "fusion_engine.gaussian_weight",
  108|                 "fusion_engine.neural_weight",
  109|                 "fusion_engine.llm_weight",
  110|                 "fusion_engine.llm_lower_band",
  111|                 "fusion_engine.llm_upper_band",
  112|                 "fusion_engine.enable_llm",
  113|                 "fusion_engine.tier_full",
  114|                 "fusion_engine.tier_half",
  115|                 "fusion_engine.tier_quarter",
  116|                 "fusion_engine.conflict_resolution_policy",
  117|                 "fusion_engine.min_consensus_signals",
  118|                 "fusion_engine.min_consensus_agreement",
  119|             ]
  120|         )
  121|         self.config_sections_read = sorted(sections)
  122|         self.config_keys_read = keys
  123|         self.artifact_info = {
  124|             "path": None,
  125|             "note": "compose of four live engines + FusionEngine.compute",
  126|             "neural_fn": None,
  127|             "llm_fn": None,
  128|             "zone_artifact": self._zone.artifact_info,
  129|         }
  130|         self._weights = {
  131|             "crt": cfg.weight_crt,
  132|             "ema_momentum_kernel": cfg.weight_ema_momentum_kernel,
  133|             "feature_cluster_similarity": cfg.weight_feature_cluster_similarity,
  134|             "candle_commitment": cfg.weight_candle_commitment,
  135|         }

### research.model_runners.adapters.gaussian:GaussianAdapter.__init__  (src/research/model_runners/adapters/gaussian.py:14-32)
   14|     def __init__(
   15|         self,
   16|         *,
   17|         contract: ModelContract,
   18|         prod_config: dict[str, Any],
   19|         instrument: str,
   20|     ):
   21|         self.contract = contract
   22|         if not instrument:
   23|             raise ValueError("instrument is required for gaussian adapter")
   24| 
   25|         require_section(prod_config, "engine_runner")
   26|         # Pass instrument explicitly — do not rely on engine's internal instrument default.
   27|         # The fusion slot is EmaMomentumKernel. nb_outcome_classifier is a separate model_id.
   28|         engine_cfg: dict[str, Any] = {"instrument": instrument}
   29|         self._engine = EmaMomentumKernel(engine_cfg, instrument=instrument)
   30|         self.config_sections_read = ["engine_runner"]
   31|         self.config_keys_read = []
   32|         self.artifact_info = None

### research.model_runners.adapters.crt_structure_rule_score:CrtScoreAdapter.__init__  (src/research/model_runners/adapters/crt_structure_rule_score.py:13-41)
   13|     def __init__(self, *, contract: ModelContract, prod_config: dict[str, Any]):
   14|         self.contract = contract
   15|         crt = require_section(prod_config, "crt_engine")
   16|         if "score_component_weights" not in crt:
   17|             raise KeyError(
   18|                 "missing production config: crt_engine.score_component_weights"
   19|             )
   20|         raw = crt["score_component_weights"]
   21|         if not isinstance(raw, (list, tuple)) or len(raw) != 4:
   22|             raise ValueError(
   23|                 "crt_engine.score_component_weights must be a 4-tuple, "
   24|                 f"got {raw!r}"
   25|             )
   26|         weights: list[float] = []
   27|         for c in raw:
   28|             if isinstance(c, bool) or not isinstance(c, (int, float)):
   29|                 raise ValueError(
   30|                     f"crt_engine.score_component_weights entries must be numeric, got {c!r}"
   31|                 )
   32|             fv = float(c)
   33|             if fv != fv or fv < 0.0:  # NaN check without math import
   34|                 raise ValueError(
   35|                     f"crt_engine.score_component_weights must be finite non-negative, got {c!r}"
   36|                 )
   37|             weights.append(fv)
   38|         self._weights = tuple(weights)
   39|         self.config_sections_read = ["crt_engine"]
   40|         self.config_keys_read = ["crt_engine.score_component_weights"]
   41|         self.artifact_info = None

### research.model_runners.adapters.feature_cluster_similarity:ZoneGateAdapter.__init__  (src/research/model_runners/adapters/feature_cluster_similarity.py:17-104)
   17|     def __init__(
   18|         self,
   19|         *,
   20|         contract: ModelContract,
   21|         prod_config: dict[str, Any],
   22|         repo_root: Path,
   23|     ):
   24|         self.contract = contract
   25|         er = require_section(prod_config, "engine_runner")
   26|         feature_cluster_similarity_registry_path = str(
   27|             require_key(er, "feature_cluster_similarity_registry_path", path="engine_runner")
   28|         )
   29|         feature_cluster_similarity_min_samples = int(
   30|             require_key(er, "feature_cluster_similarity_min_samples", path="engine_runner")
   31|         )
   32|         feature_cluster_similarity_cluster_threshold = float(
   33|             require_key(er, "feature_cluster_similarity_cluster_threshold", path="engine_runner")
   34|         )
   35|         execution_mode = str(
   36|             require_key(er, "feature_cluster_similarity_execution_mode", path="engine_runner")
   37|         )
   38|         zone_gate_cfg = require_key(er, "feature_cluster_similarity", path="engine_runner")
   39|         if not isinstance(zone_gate_cfg, dict):
   40|             raise KeyError(
   41|                 "engine_runner.feature_cluster_similarity must be a mapping, "
   42|                 f"got {type(zone_gate_cfg).__name__}"
   43|             )
   44|         top_k = int(require_key(zone_gate_cfg, "top_k", path="engine_runner.feature_cluster_similarity"))
   45|         cluster_min_n = int(
   46|             require_key(zone_gate_cfg, "cluster_min_n", path="engine_runner.feature_cluster_similarity")
   47|         )
   48|         cluster_spread_max = float(
   49|             require_key(
   50|                 zone_gate_cfg, "cluster_spread_max", path="engine_runner.feature_cluster_similarity"
   51|             )
   52|         )
   53| 
   54|         # R2: full 39-float per-bar vector emission is opt-in. Strict read —
   55|         # model_runners.emit_vectors must exist (no soft default).
   56|         mr = require_section(prod_config, "model_runners")
   57|         self._emit_vectors = bool(
   58|             require_key(mr, "emit_vectors", path="model_runners")
   59|         )
   60| 
   61|         resolved = resolve_zone_gate_runtime(how_path=feature_cluster_similarity_registry_path)
   62|         artifact_path = Path(resolved.require_artifact())
   63|         if not artifact_path.is_file():
   64|             # resolve may return relative path
   65|             candidate = repo_root / artifact_path
   66|             if candidate.is_file():
   67|                 artifact_path = candidate
   68|             else:
   69|                 raise FileNotFoundError(
   70|                     f"zone registry artifact missing: {artifact_path}"
   71|                 )
   72| 
   73|         # Construct gate with explicit path + knobs (no get_zone_gate default path).
   74|         self._gate = BitNetZoneGate(
   75|             zone_path=str(artifact_path),
   76|             enabled=True,
   77|             config={
   78|                 "feature_cluster_similarity_min_samples": feature_cluster_similarity_min_samples,
   79|                 "zone_gate_top_k": top_k,
   80|             },
   81|         )
   82|         self._feature_cluster_similarity_cluster_threshold = feature_cluster_similarity_cluster_threshold
   83|         self._cluster_min_n = cluster_min_n
   84|         self._cluster_spread_max = cluster_spread_max
   85|         self._execution_mode = execution_mode
   86| 
   87|         self.config_sections_read = ["engine_runner", "model_runners"]
   88|         self.config_keys_read = [
   89|             "engine_runner.feature_cluster_similarity_registry_path",
   90|             "engine_runner.feature_cluster_similarity_min_samples",
   91|             "engine_runner.feature_cluster_similarity_cluster_threshold",
   92|             "engine_runner.feature_cluster_similarity_execution_mode",
   93|             "engine_runner.feature_cluster_similarity",
   94|             "engine_runner.feature_cluster_similarity.top_k",
   95|             "engine_runner.feature_cluster_similarity.cluster_min_n",
   96|             "engine_runner.feature_cluster_similarity.cluster_spread_max",
   97|             "model_runners.emit_vectors",
   98|         ]
   99|         self.artifact_info = {
  100|             "path": str(artifact_path),
  101|             "sha256": sha256_file(artifact_path),
  102|             "how_path": feature_cluster_similarity_registry_path,
  103|             "emit_vectors": self._emit_vectors,
  104|         }
STUBS (callees outside this flow - signature + first docstring line only)
- research.model_runners.contracts:get_contract  src/research/model_runners/contracts.py:547  `def get_contract(model_id: str) -> ModelContract:`
- research.model_runners.adapters.execution_plan:ExecutionPlanAdapter.__init__  src/research/model_runners/adapters/execution_plan.py:113  `def __init__(`
- research.model_runners.adapters.bitnet:BitNetAdapter.__init__  src/research/model_runners/adapters/bitnet.py:13  `def __init__(self, *, contract: ModelContract, prod_config: dict[str, Any]):`
- research.model_runners.adapters.tradenet:TradeNetAdapter.__init__  src/research/model_runners/adapters/tradenet.py:14  `def __init__(`
- research.model_runners.adapters.rr_trained:RRTrainedAdapter.__init__  src/research/model_runners/adapters/rr_trained.py:113  `def __init__(`
- research.model_runners.adapters.crt_state_machine:CrtStateMachineAdapter.__init__  src/research/model_runners/adapters/crt_state_machine.py:19  `def __init__(`
- research.model_runners.adapters.gaussian_ml:GaussianMLAdapter.__init__  src/research/model_runners/adapters/gaussian_ml.py:20  `def __init__(`
- research.model_runners.adapters.envelope_net:EnvelopeNetAdapter.__init__  src/research/model_runners/adapters/envelope_net.py:24  `def __init__(`
- engines.candle_commitment:CandleCommitment.__init__  src/engines/candle_commitment.py:40  `def __init__(self, config: dict):`
- research.model_runners.require_config:require_section  src/research/model_runners/require_config.py:25  `def require_section(config: Mapping[str, Any], section: str) -> Mapping[str, Any]:`  - Return top-level production config section; must be a mapping.
- research.model_runners.require_config:require_key  src/research/model_runners/require_config.py:13  `def require_key(mapping: Mapping[str, Any], key: str, *, path: str) -> Any:`  - Return mapping[key] or raise KeyError('missing production config: path.key').
- core.decision_engine:DecisionEngine.__init__  src/core/decision_engine.py:107  `def __init__(self, config=None, fallback_n: int | None = None):`

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
core.fusion_engine.FusionConfig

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


============================== PACKET B-0260 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0260 (tier B) - root research.model_runners.adapters.bitnet:BitNetAdapter.score_bar
- Intended behaviour (spec):
  [research.model_runners.adapters] (authority: src/research/model_runners/adapters.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Model adapters — call production engines only.
  [research.model_runners.adapters.bitnet] (authority: src/research/model_runners/adapters/bitnet.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - BitNet hard-reject gate adapter (off-spine observe; does not flip use_bitnet).
  [research.model_runners.substrate] (authority: src/research/model_runners/substrate.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Historical OHLCV + FeaturePipeline substrate (one load path).
  - Warmup policy (invariant): FeaturePipeline runs on the full loaded CSV; scoring window is applied after enrichment.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): BitNetAdapter.score_bar -> require_feature_keys
- Called from: research.model_runners.adapters.crt_structure_rule_score:CrtScoreAdapter.score_bar, research.model_runners.adapters.dual_engine:_DualEngineAdapterBase._require, research.model_runners.adapters.execution_plan:ExecutionPlanAdapter.score_bar, research.model_runners.adapters.gaussian:GaussianAdapter.score_bar, research.model_runners.adapters.rr_polarity:RRPolarityAdapter.score_bar

CODE (only these functions are under review; STUBS are context only)
### research.model_runners.adapters.bitnet:BitNetAdapter.score_bar  (src/research/model_runners/adapters/bitnet.py:37-54)
   37|     def score_bar(self, bar: BarContext) -> dict[str, Any]:
   38|         require_feature_keys(bar.features, LEGACY6_KEYS)
   39|         feat = {k: float(bar.features[k]) for k in LEGACY6_KEYS}
   40|         # CRT serve aliases if present (FM-027/028)
   41|         if "displacement_retrace" in bar.features:
   42|             feat["displacement_retrace"] = float(bar.features["displacement_retrace"])
   43|         if "displacement_atr_ratio" in bar.features:
   44|             feat["displacement_atr_ratio"] = float(bar.features["displacement_atr_ratio"])
   45|         confidence = float(bitnet_score(feat))
   46|         return {
   47|             "score": confidence,
   48|             "confidence": confidence,
   49|             "threshold": self._threshold,
   50|             "would_reject": bool(confidence < self._threshold),
   51|             "use_bitnet_prod": self._use_bitnet_prod,
   52|             "feature_keys_used": list(LEGACY6_KEYS),
   53|             "semantic": "bitnet_hard_reject_confidence",
   54|         }

### research.model_runners.substrate:require_feature_keys  (src/research/model_runners/substrate.py:161-166)
  161| def require_feature_keys(
  162|     features: Mapping[str, float], keys: Sequence[str]
  163| ) -> None:
  164|     missing = [k for k in keys if k not in features]
  165|     if missing:
  166|         raise KeyError(f"features missing required keys: {missing}")
STUBS (callees outside this flow - signature + first docstring line only)
- bitnet.bitnet_inference:bitnet_score  src/bitnet/bitnet_inference.py:325  `def bitnet_score(features: dict) -> float:`  - Input:  CRT features dict (canonical keys only)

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


============================== PACKET B-0261 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0261 (tier B) - root research.model_runners.adapters.crt_state_machine:CrtStateMachineAdapter.score_bar
- Intended behaviour (spec):
  [research.model_runners.adapters] (authority: src/research/model_runners/adapters.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Model adapters — call production engines only.
  [research.model_runners.adapters.crt_state_machine] (authority: src/research/model_runners/adapters/crt_state_machine.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Full CRTEngine state machine on sequential candles (not fusion crt_structure_rule_score).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): CrtStateMachineAdapter.score_bar
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### research.model_runners.adapters.crt_state_machine:CrtStateMachineAdapter.score_bar  (src/research/model_runners/adapters/crt_state_machine.py:115-165)
  115|     def score_bar(self, bar: BarContext) -> dict[str, Any]:
  116|         o = bar.ohlcv
  117|         ts = bar.timestamp
  118|         # Chronological order is a hard precondition: process_candle() mutates
  119|         # persistent engine state, so an out-of-order bar silently corrupts the
  120|         # FSM trajectory. Fail loudly instead.
  121|         if self._last_ts is not None and ts < self._last_ts:
  122|             raise RuntimeError(
  123|                 f"crt_state_machine requires chronological bars: {ts} < {self._last_ts}"
  124|             )
  125|         self._last_ts = ts
  126|         # process_candle() re-stamps index from its own monotonic counter, so the
  127|         # value passed here is positional only.
  128|         idx = bar.bar_index + self._seed_n
  129|         candle = Candle(
  130|             timestamp=pd.Timestamp(ts).to_pydatetime(),
  131|             open=float(o["open"]),
  132|             high=float(o["high"]),
  133|             low=float(o["low"]),
  134|             close=float(o["close"]),
  135|             volume=float(o["volume"]),
  136|             index=idx,
  137|         )
  138|         # [EPIC-84 A3b] the substrate's canonical features for this bar (the engine reads the
  139|         # three intent keys at RETEST; a missing key rejects that retest -- never a fallback).
  140|         result = self._engine.process_candle(candle, htf_candle_id="offline",
  141|                                              bar_features=dict(bar.features))
  142|         if not isinstance(result, dict):
  143|             raise TypeError(f"process_candle must return dict, got {type(result)}")
  144|         if "action" not in result:
  145|             raise KeyError("CRTEngine.process_candle result missing 'action'")
  146|         action = str(result["action"])
  147|         state_val = result["state"] if "state" in result else None
  148|         if self._emit == "events" and action in ("NONE", "", "none"):
  149|             return {
  150|                 "score": 0.0,
  151|                 "action": action,
  152|                 "state": state_val,
  153|                 "emitted": False,
  154|                 "native_keys": list(result.keys()),
  155|             }
  156|         out = dict(result)
  157|         out["emitted"] = True
  158|         for k, v in list(out.items()):
  159|             if hasattr(v, "value") and not isinstance(v, (str, int, float, bool)):
  160|                 out[k] = str(v.value)
  161|             elif not isinstance(v, (str, int, float, bool, list, dict, type(None))):
  162|                 out[k] = str(v)
  163|         if "score" not in out:
  164|             out["score"] = 1.0 if action not in ("NONE", "", "none") else 0.0
  165|         return out
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.crt_engine_v2:CRTEngine.process_candle  src/config_layer/crt_engine_v2.py:3657  `def process_candle(`  - `parent_state`: ParentCRTTrack.bias (C3 direction or NONE).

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

