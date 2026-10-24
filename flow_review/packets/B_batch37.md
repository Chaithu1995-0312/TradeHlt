
============================== PACKET B-0328 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0328 (tier B) - root research.provenance:sha256_file
- Intended behaviour (spec):
  [research.provenance] (authority: src/research/provenance.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - provenance.py — versioned realism/method stamps for research artifacts.
  - Every `edge_report.json` carries these so a stored verdict is permanently interpretable: the assumed execution reality, the cost model, and (at M4) the qualification method. The research↔spine realism difference is therefore self-documenting and greppable — it can never drift unnoticed. Bump a version whenever the thing it names changes.
  - target-strategy-architecture.md §14.D also asks for "config hash, feature schema hash" on every experiment record — `production_config_block()` below closes that: it stamps which PRODUCTION config (ACTIVE_VERSION + its hash) and which canonical feature schema were live when the research ran, so a finding can be tied back to the spine truth it was measured against. This is DISTINCT from `cfg.sha256()` (the research config's own hash, stamped separately at each call site) — one says "which research recipe", this says "which spine truth". `strategy_id` is deliberately NOT stamped here: no researc
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): sha256_file -> utc_stamp_compact [i] -> utc_now_iso [i] -> write_report [i]
- Called from: scripts.analysis.blind_label_sample:_load_frame, scripts.analysis.crt_xauusd_runtime_trace:_run_backtest, scripts.analysis.feature_pipeline_fc05_closure:main, scripts.analysis.feature_semantic_adjudication_pass_a:_load_ohlcv, scripts.analysis.feature_trace_report:main

CODE (only these functions are under review; STUBS are context only)
### research.provenance:sha256_file  (src/research/provenance.py:171-177)
  171| def sha256_file(path: str | PathLike) -> str:
  172|     """Streaming SHA-256 hex digest of a file (1 MiB chunks; corpora are large)."""
  173|     h = hashlib.sha256()
  174|     with open(path, "rb") as f:
  175|         for chunk in iter(lambda: f.read(1 << 20), b""):
  176|             h.update(chunk)
  177|     return h.hexdigest()

### research.provenance:write_report  (src/research/provenance.py:190-229)
  190| def write_report(
  191|     out_dir: Path,
  192|     stem: str,
  193|     body: dict,
  194|     *,
  195|     extra_manifest: dict | None = None,
  196|     include_body_sha256: bool = True,
  197| ) -> "tuple[Path, Path]":
  198|     """Write `body` -> `{stem}.json` (deterministic, sort_keys, indent=2 — no wall-clock, safe
  199|     to byte-compare across runs) plus a sibling `{stem}_manifest.json` carrying `generated_at`
  200|     (`datetime.now(timezone.utc).isoformat()`) + `git_commit()` + (by default) the report's own
  201|     `body_sha256`, merged with any caller-supplied `extra_manifest` fields.
  202| 
  203|     Research-framework consolidation Phase 4 (2026-09-17): centralizes a report+manifest split
  204|     already hand-written IDENTICALLY in `ablate_zone_thr_xauusd_fusion.py`,
  205|     `diagnose_gaussian_pivotality.py`, and (minus `body_sha256`, hence the opt-out flag)
  206|     `transition_information.py`. `generated_at` deliberately uses the same raw
  207|     `datetime.now(timezone.utc).isoformat()` those scripts (and `research.cli.cmd_run`) already
  208|     use — NOT `utc_now_iso()` above, which is a different, more compact format used elsewhere —
  209|     so migrating a script onto this function does not change its manifest's timestamp shape.
  210| 
  211|     Returns `(report_path, manifest_path)`.
  212|     """
  213|     out_dir.mkdir(parents=True, exist_ok=True)
  214|     body_json = json.dumps(body, sort_keys=True, indent=2)
  215|     report_path = out_dir / f"{stem}.json"
  216|     report_path.write_text(body_json, encoding="utf-8")
  217| 
  218|     manifest: dict = {
  219|         "generated_at": datetime.now(timezone.utc).isoformat(),
  220|         "git_commit": git_commit(),
  221|     }
  222|     if include_body_sha256:
  223|         manifest["body_sha256"] = hashlib.sha256(body_json.encode("utf-8")).hexdigest()
  224|     if extra_manifest:
  225|         manifest.update(extra_manifest)
  226| 
  227|     manifest_path = out_dir / f"{stem}_manifest.json"
  228|     manifest_path.write_text(json.dumps(manifest, sort_keys=True, indent=2), encoding="utf-8")
  229|     return report_path, manifest_path
STUBS (callees outside this flow - signature + first docstring line only)
- research.provenance:git_commit  src/research/provenance.py:162  `def git_commit() -> str:`  - HEAD commit of the git repo containing the process cwd, or ``"unknown"`` on any failure.
TRIVIAL (omitted, <= 4 lines): utc_stamp_compact, utc_now_iso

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


============================== PACKET B-0329 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0329 (tier B) - root research.cli:cmd_qualify
- Intended behaviour (spec):
  [research.provenance] (authority: src/research/provenance.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - provenance.py — versioned realism/method stamps for research artifacts.
  - Every `edge_report.json` carries these so a stored verdict is permanently interpretable: the assumed execution reality, the cost model, and (at M4) the qualification method. The research↔spine realism difference is therefore self-documenting and greppable — it can never drift unnoticed. Bump a version whenever the thing it names changes.
  - target-strategy-architecture.md §14.D also asks for "config hash, feature schema hash" on every experiment record — `production_config_block()` below closes that: it stamps which PRODUCTION config (ACTIVE_VERSION + its hash) and which canonical feature schema were live when the research ran, so a finding can be tied back to the spine truth it was measured against. This is DISTINCT from `cfg.sha256()` (the research config's own hash, stamped separately at each call site) — one says "which research recipe", this says "which spine truth". `strategy_id` is deliberately NOT stamped here: no researc
  [research.qualification] (authority: src/research/qualification.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - qualification.py — M4 QualificationGate for the Edge Discovery Program.
  - The rejection gate. A hypothesis is PROMOTE only if it clears **seven ordered gates**:
  - 1. sample size — n >= min_samples (else INSUFFICIENT) 2. expectancy (NET) — E[R] >= expectancy_min 3. profit factor (NET) — PF >= pf_min 4. beats control — E[R] > the WINNING control's E[R] (baseline_delta > 0) 5. OOS retention — IS & OOS both E[R] > 0 AND oos/is >= oos_retention_min 6. permutation sig. — one-sided two-sample permutation p (vs winning control) <= alpha 7. Benjamini-Hochberg — survives FDR correction across all hypotheses in the cohort
  - Gates 1–6 are per-hypothesis and short-circuit (the first failure is `reject_reasons[0]`, i.e. the nearest failure gate). Gate 7 is a cohort-level multiple-comparison correction — **the single most important defense against a broad search becoming a false-discovery engine.** Everything is NET of costs (EdgeAggregator already nets).
  - ISOLATION: pure stdlib + research-internal imports only — never the live spine. DETERMINISM: the permutation RNG is seeded from the hypothesis name, so verdicts are byte-reproducible.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): permutation_p_value -> _mean -> _seed_for [i] -> benjamini_hochberg [i] -> finalize [i] -> _summary -> provenance_block [i] -> truth_standard_block
- Called from: research.cli:cmd_qualify, research.cross_sectional:_evaluate, research.cross_sectional:qualify, research.cross_sectional:qualify_harvest, research.forensics:build_report
KNOWN (already recorded - do NOT re-report these):
- F-042: The weekly liquidity-sweep ontology (ICT/CRT Mon+Tue accumulation -> Wed-Fri sweep -> reversal) does NOT clear the M4 gate on FX majors — Pr
- F-054: Bottom-up feature-DAG certification: L0→L2 frontier PROMOTED with mechanical transitive invalidation; B2A conditionality resolved; B2B STOPP

CODE (only these functions are under review; STUBS are context only)
### research.qualification:permutation_p_value  (src/research/qualification.py:107-141)
  107| def permutation_p_value(
  108|     hyp_rrs: list[float], ctrl_rrs: list[float], n_permutations: int, seed: int
  109| ) -> float:
  110|     """One-sided two-sample permutation test: P(perm mean-diff >= observed) under the
  111|     null that hypothesis and control samples are exchangeable. Deterministic (seeded).
  112|     Returns 1.0 when either sample is empty or n_permutations <= 0 (cannot reject).
  113| 
  114|     PERMUTATION_METHOD_VERSION 1.0 — exact two-sample permutation, computed by sampling
  115|     only the SMALLER group's sum each iteration (the other group's mean follows from
  116|     total - s). This is the identical statistic to shuffle-and-split, at
  117|     O(n_permutations * min(nh, nc)) instead of O(n_permutations * (nh + nc)) — so a
  118|     346k-sample control no longer blows up the cost when the hypothesis is sparse."""
  119|     import random
  120| 
  121|     nh, nc = len(hyp_rrs), len(ctrl_rrs)
  122|     if nh == 0 or nc == 0 or n_permutations <= 0:
  123|         return 1.0
  124|     observed = _mean(hyp_rrs) - _mean(ctrl_rrs)
  125|     pool = list(hyp_rrs) + list(ctrl_rrs)
  126|     total = sum(pool)
  127|     n = nh + nc
  128|     k = min(nh, nc)                     # sample the smaller side
  129|     rng = random.Random(seed)
  130|     ge = 0
  131|     for _ in range(n_permutations):
  132|         s = 0.0
  133|         for i in rng.sample(range(n), k):
  134|             s += pool[i]
  135|         if k == nh:                     # sampled group == hypothesis
  136|             diff = (s / nh) - ((total - s) / nc)
  137|         else:                           # sampled group == control
  138|             diff = ((total - s) / nh) - (s / nc)
  139|         if diff >= observed:
  140|             ge += 1
  141|     return (ge + 1) / (n_permutations + 1)   # add-one ⇒ never reports p=0

### research.qualification:benjamini_hochberg  (src/research/qualification.py:144-154)
  144| def benjamini_hochberg(pvalues: dict[str, float], alpha: float) -> set[str]:
  145|     """Return the set of names whose p-values survive BH FDR control at `alpha`."""
  146|     if not pvalues:
  147|         return set()
  148|     items = sorted(pvalues.items(), key=lambda kv: kv[1])
  149|     m = len(items)
  150|     max_k = 0
  151|     for i, (_name, p) in enumerate(items, start=1):
  152|         if p <= (i / m) * alpha:
  153|             max_k = i
  154|     return {items[i][0] for i in range(max_k)}

### research.qualification:finalize  (src/research/qualification.py:241-266)
  241| def finalize(state: _GateState, bh_survivors: set[str], qcfg: QualConfig) -> EdgeReport:
  242|     """Apply gate 7 (cohort BH) and produce the verdict-filled EdgeReport."""
  243|     reasons = list(state.reject_reasons)
  244|     if state.passed_1_to_6 and state.report.hypothesis not in bh_survivors:
  245|         reasons.append(
  246|             f"FAILED_gate7_bh: p={round(state.p_value, 4)} not significant after "
  247|             f"Benjamini-Hochberg FDR={qcfg.significance_alpha}")
  248| 
  249|     if state.insufficient:
  250|         verdict = "INSUFFICIENT"
  251|     elif reasons:
  252|         verdict = "REJECT"
  253|     else:
  254|         verdict = "PROMOTE"
  255| 
  256|     return dataclasses.replace(
  257|         state.report,
  258|         is_metrics=_summary(state.is_report),
  259|         oos_metrics=_summary(state.oos_report),
  260|         oos_retention=round(state.oos_retention, 4),
  261|         baseline_name=state.baseline_name,
  262|         baseline_delta=round(state.baseline_delta, 4),
  263|         p_value=round(state.p_value, 6),
  264|         verdict=verdict,
  265|         reject_reasons=reasons,
  266|     )

### research.provenance:provenance_block  (src/research/provenance.py:232-255)
  232| def provenance_block(
  233|     exit_model: str,
  234|     round_trip_bps: float,
  235|     *,
  236|     tie_break: str,
  237|     cost_model: dict | None = None,
  238|     fill_model: dict | None = None,
  239| ) -> dict:
  240|     """Realism + cost-model + production-truth provenance (M4 adds qual/method versions).
  241| 
  242|     `tie_break` is REQUIRED (CH-measurement-basis-declaration) — see
  243|     `truth_standard_block`'s docstring for the rationale and the `UNSTAMPED` escape
  244|     hatch. `cost_model` / `fill_model` pass through to `truth_standard_block`; omitting
  245|     both reproduces the historical block exactly (aside from the now-required tie_break).
  246|     """
  247|     return {
  248|         "truth_standard": truth_standard_block(
  249|             exit_model, round_trip_bps, tie_break=tie_break,
  250|             cost_model=cost_model, fill_model=fill_model,
  251|         ),
  252|         "research_cost_model_version": RESEARCH_COST_MODEL_VERSION,
  253|         "spine_cost_model_version": SPINE_COST_MODEL_VERSION,
  254|         **production_config_block(),
  255|     }

### research.provenance:truth_standard_block  (src/research/provenance.py:44-104)
   44| def truth_standard_block(
   45|     exit_model: str,
   46|     round_trip_bps: float,
   47|     *,
   48|     tie_break: str,
   49|     cost_model: dict | None = None,
   50|     fill_model: dict | None = None,
   51| ) -> dict:
   52|     """The execution-reality stamp for a research artifact.
   53| 
   54|     `cost_model` / `fill_model` are optional and ADDITIVE: when both are omitted the
   55|     returned dict is byte-identical to the pre-2026-08-19 shape (except for `tie_break`
   56|     — see below), so every existing artifact keeps its provenance unchanged.
   57| 
   58|     Supply them when a run uses the SEM-015 component cost model or the SEM-016
   59|     adverse-fill model, so a result carries the ruler that produced it. A result whose
   60|     measurement basis cannot be recovered from its own artifact is precisely the gap
   61|     MEASUREMENT_CONTRACT.md was written about.
   62| 
   63|     `tie_break` is REQUIRED, no default (CH-measurement-basis-declaration). Before this
   64|     change the field was hardcoded `"SL_before_TP"` with no parameter at all — happened
   65|     to be accurate for every current caller (all measure via `forward_walk`, which
   66|     hardcodes the SL-first convention in both exit models), but was a structurally
   67|     unguarded declaration: it could not have tracked a caller using the `optimistic`
   68|     arm, which exists and is reachable (`multi_tp_walk`/`reference_walker`). Pass the
   69|     governance.measurement_basis constant your caller actually measured under; a caller
   70|     that genuinely cannot name its own basis passes `UNSTAMPED` explicitly — never a
   71|     plausible-looking guess. Canonicalised through the same alias table `can_compare`
   72|     uses, so `"SL_before_TP"` (the historical literal) still resolves to `"production"`.
   73| 
   74|     Args:
   75|         cost_model: e.g. `ComponentCostModel.provenance()` — model id, instrument,
   76|             source manifest sha256, per-component values, entry-slippage basis.
   77|         fill_model: how a triggered stop filled, e.g.
   78|             `{"model": "adverse_fill", "ontology_id": "SEM-016",
   79|               "stop_slippage": 0.09, "model_gaps": True}`.
   80|     """
   81|     _tie_break = canonicalise("tie_break", tie_break)
   82|     if _tie_break is None:
   83|         raise ValueError(
   84|             f"truth_standard_block: tie_break={tie_break!r} is not a recognised "
   85|             "measurement_basis.TIE_BREAKS member or alias — pass UNSTAMPED explicitly "
   86|             "if the caller genuinely cannot name its basis, never a guess."
   87|         )
   88|     block = {
   89|         "version": TRUTH_STANDARD_VERSION,
   90|         "exit_geometry": exit_model,
   91|         "slippage_model": f"flat_{round_trip_bps:g}bps",
   92|         "tie_break": _tie_break,
   93|     }
   94|     if cost_model is not None:
   95|         # The flat bps figure is retained above as provenance of what WOULD have been
   96|         # charged, so a reader can see both rulers side by side rather than only the
   97|         # one that won.
   98|         block["slippage_model"] = require(
   99|             cost_model, "cost_model_id", section_name="cost_model",
  100|             consumer="truth_standard_block")
  101|         block["flat_bps_superseded"] = f"flat_{round_trip_bps:g}bps"
  102|         block["cost_model"] = cost_model
  103|     block["fill_model"] = fill_model if fill_model is not None else "perfect_stop_fill"
  104|     return block
STUBS (callees outside this flow - signature + first docstring line only)
- research.provenance:production_config_block  src/research/provenance.py:107  `def production_config_block() -> dict:`  - Which PRODUCTION config + canonical feature schema were live for this research run.
- governance.measurement_basis:canonicalise  src/governance/measurement_basis.py:121  `def canonicalise(axis: str, value) -> Optional[str]:`  - Resolve any known spelling of ``value`` on ``axis`` to its ONE canonical member.
- config_layer.strict_config:require  src/config_layer/strict_config.py:90  `def require(`  - Return ``section[key]``; raise ``ConfigKeyMissingError`` if the key is absent.
TRIVIAL (omitted, <= 4 lines): _mean, _seed_for, _summary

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


============================== PACKET B-0330 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0330 (tier B) - root research.qualify_matrix:csv_map
- Intended behaviour (spec):
  [research.qualify_matrix] (authority: src/research/qualify_matrix.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - qualify_matrix.py — shared scope-loop helpers for the QUALIFY family of research drivers.
  - Research-framework consolidation Phase 2 (2026-09-14). The `scripts/research/qualify_*.py` drivers (Programs 1/3/3A/5/6/6b/7/8/…) each build the same two primitives before running the M4 gate (`research.qualification`): a `{instrument: csv_path}` map filtered to the requested instruments, and "which control wins this scope by pooled net expectancy" (== the CLI's own `cli.cmd_qualify` semantics). Both were copy-pasted byte-for-byte (AST-normalized) across 6–10 drivers each. This module names them once; each duplicate was replaced in place by a same-named import (`from research.qualify_matrix im
  - Adds NO statistics — `winning_control` only calls `research.qualification._net_rrs` and `EdgeAggregator.aggregate`, exactly as every replaced copy did.
  - Originals: archive/research_framework_phase2*_2026-09-14/. Parity pinned by tests/research/test_qualify_matrix.py against verbatim copies of every replaced variant.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): csv_map -> winning_control [i]
- Called from: scripts.research.qualify_carry:main, scripts.research.qualify_cross_sectional:main, scripts.research.qualify_fx_metals:_run_family, scripts.research.qualify_harvest:main, scripts.research.qualify_htf:_run_family

CODE (only these functions are under review; STUBS are context only)
### research.qualify_matrix:csv_map  (src/research/qualify_matrix.py:28-38)
   28| def csv_map(cfg: ResearchConfig, instruments: Sequence[str]) -> dict[str, str]:
   29|     """{instrument: csv_path} for every `cfg.pattern` match under `cfg.data_dir` whose
   30|     underscore-split stem prefix is in `instruments` (e.g. `BNBUSDT_M15.csv` -> `BNBUSDT`)."""
   31|     data_dir = Path(cfg.data_dir)
   32|     keep = set(instruments)
   33|     out: dict[str, str] = {}
   34|     for p in sorted(data_dir.glob(cfg.pattern)):
   35|         inst = p.stem.split("_")[0]
   36|         if inst in keep:
   37|             out[inst] = str(p)
   38|     return out

### research.qualify_matrix:winning_control  (src/research/qualify_matrix.py:41-64)
   41| def winning_control(
   42|     per_by_hyp: dict[str, dict[str, list]],
   43|     control_names: Sequence[str],
   44|     scope_instruments: Sequence[str],
   45|     agg: EdgeAggregator,
   46|     cost: CostModel,
   47| ) -> tuple[str, list[float], float]:
   48|     """Highest pooled NET-expectancy control over the scope (== cli.cmd_qualify semantics).
   49| 
   50|     Returns (name, net_rr_sequence, expectancy_rr); ("none", [], 0.0) if `control_names` is empty.
   51|     """
   52|     win_name, win_rrs, win_exp = "none", [], float("-inf")
   53|     for name in sorted(control_names):
   54|         per = {i: per_by_hyp[name][i] for i in scope_instruments}
   55|         rrs: list[float] = []
   56|         for outs in per.values():
   57|             rrs.extend(_net_rrs(outs, cost))
   58|         rep = agg.aggregate(name, sorted(scope_instruments),
   59|                             [o for outs in per.values() for o in outs], cost_model=cost)
   60|         if rep.expectancy_rr > win_exp:
   61|             win_name, win_rrs, win_exp = name, rrs, rep.expectancy_rr
   62|     if win_exp == float("-inf"):
   63|         win_name, win_rrs, win_exp = "none", [], 0.0
   64|     return win_name, win_rrs, win_exp
STUBS (callees outside this flow - signature + first docstring line only)
- research.qualification:_net_rrs  src/research/qualification.py:69  `def _net_rrs(outcomes: list[Outcome], cost: CostModel) -> list[float]:`  - Net every outcome's gross R by `cost`. `exit_kind`/`direction` are passed only to a

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.aggregate[2]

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


============================== PACKET B-0331 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0331 (tier B) - root research.rc003_distinct_object.driver:run_rc003
- Intended behaviour (spec):
  [research.rc003_distinct_object.driver] (authority: src/research/rc003_distinct_object/driver.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - RC-003 driver — executes the frozen pre-registration, nothing more.
  - Every population rule, test, referent, alpha, and stop condition below is fixed by ``docs/research/preregistration-rc003-distinct-object.md``. Nothing here may be tuned after a result is seen; a null is registered, not re-cut.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): run_rc003 -> frozen_prefix_sha256 -> build_populations -> _beyond -> _ref_value -> _swept_side -> _control_beyond -> block_bootstrap_prop_diff
- Called from: scripts.research.rc003_distinct_object:main
KNOWN (already recorded - do NOT re-report these):
- F-081: The Visual CRT trade object (chart-visible pool -> sweep -> F-074 directional displacement) carries NO directional edge on XAUUSD — both pre
- F-083: A sealed measurement contract declared an OOS split and two control benchmarks and its run executed neither — 1 of 8 declared evidence artif
- F-090: A frozen t=0 mother-range inside-close trade (SEM-026) meets its diagnostic holdout gate on XAUUSD M15 and still grants no economic authorit
- F-095: Sealed Sujan nested veto chain (SEM-031 / MC-SUJAN-XAUUSD-M15-V1) is a powered REJECT on XAUUSD M15 — gross ≈0, net negative; SEM-023 never 

CODE (only these functions are under review; STUBS are context only)
### research.rc003_distinct_object.driver:run_rc003  (src/research/rc003_distinct_object/driver.py:335-467)
  335| def run_rc003(corpus: str | Path, out_dir: str | Path, instrument: str = "XAUUSD") -> dict:
  336|     out = Path(out_dir)
  337|     out.mkdir(parents=True, exist_ok=True)
  338| 
  339|     actual = frozen_prefix_sha256()
  340|     if actual != PREREG_SHA256:
  341|         raise RuntimeError(
  342|             f"pre-registration's FROZEN PREFIX changed since freeze: {actual} != {PREREG_SHA256}. "
  343|             "Everything above the section-12 marker is immutable; only section 12 may be appended."
  344|         )
  345| 
  346|     pop = build_populations(corpus, instrument=instrument)
  347|     n_v, n_c = len(pop.violating), len(pop.continuation)
  348| 
  349|     fingerprint = {
  350|         "corpus_path": pop.corpus_path,
  351|         "corpus_sha256": pop.corpus_sha256,
  352|         "n_raw_bars": pop.n_raw,
  353|         "n_enriched_bars": pop.n_enriched,
  354|         "n_violating": n_v,
  355|         "n_continuation": n_c,
  356|         "violating_timestamps": [pop.bars[i].timestamp for i in pop.violating],
  357|         "n_min_per_group_declared": N_MIN_PER_GROUP,
  358|         "insufficient": bool(n_v < N_MIN_PER_GROUP or n_c < N_MIN_PER_GROUP),
  359|     }
  360|     (out / "population_fingerprint.json").write_text(
  361|         json.dumps(fingerprint, indent=2), encoding="utf-8"
  362|     )
  363| 
  364|     results: dict[str, Any] = {
  365|         "prereg_frozen_prefix_sha256": PREREG_SHA256,
  366|         "prereg_freeze_whole_file_sha256": PREREG_FREEZE_SHA256,
  367|         "insufficient": fingerprint["insufficient"],
  368|         "n_violating": n_v,
  369|         "n_continuation": n_c,
  370|         "tests": {},
  371|     }
  372| 
  373|     def prop_test(name, referent, mode, alpha):
  374|         a = [(i, v) for i in pop.violating
  375|              if (v := _beyond(pop, i, referent, mode)) is not None]
  376|         b = [(i, v) for i in pop.continuation
  377|              if (v := _control_beyond(pop, i, referent, mode)) is not None]
  378|         if not a or not b:
  379|             return {"status": "NO_DATA", "n_a": len(a), "n_b": len(b)}
  380|         r = block_bootstrap_prop_diff(a, b, key=f"rc003|{name}", alpha=alpha)
  381|         r["status"] = "OK"
  382|         r["referent"] = referent
  383|         r["mode"] = mode
  384|         return r
  385| 
  386|     results["tests"]["PRIMARY_close_refA"] = prop_test(
  387|         "PRIMARY_close_refA", "A", "close", ALPHA_PRIMARY
  388|     )
  389|     results["tests"]["S1_close_refB"] = prop_test("S1_close_refB", "B", "close", ALPHA_SECONDARY)
  390|     results["tests"]["S2_extend_refA"] = prop_test("S2_extend_refA", "A", "extend", ALPHA_SECONDARY)
  391| 
  392|     # S3 — duration
  393|     dv = [(i, d) for i in pop.violating if (d := _duration_to_next_event(pop, i)) is not None]
  394|     dc = [(i, d) for i in pop.continuation if (d := _duration_to_next_event(pop, i)) is not None]
  395|     if dv and dc:
  396|         s3 = block_bootstrap_prop_diff(dv, dc, key="rc003|S3_duration", alpha=ALPHA_SECONDARY)
  397|         s3["status"] = "OK"
  398|         s3["note"] = "mean bars-to-next-structural-event; diff = violating - continuation"
  399|         results["tests"]["S3_duration"] = s3
  400|     else:
  401|         results["tests"]["S3_duration"] = {"status": "NO_DATA", "n_a": len(dv), "n_b": len(dc)}
  402| 
  403|     # §4 — referent disagreement is a declared output
  404|     dis = 0
  405|     both = 0
  406|     for i in pop.violating:
  407|         a = _beyond(pop, i, "A", "close")
  408|         b = _beyond(pop, i, "B", "close")
  409|         if a is None or b is None:
  410|             continue
  411|         both += 1
  412|         dis += int(a != b)
  413|     disagreement = {
  414|         "n_compared": both,
  415|         "n_disagree": dis,
  416|         "rate": (dis / both) if both else None,
  417|         "primary_verdict_flips": None,
  418|     }
  419|     pa = results["tests"]["PRIMARY_close_refA"]
  420|     s1 = results["tests"]["S1_close_refB"]
  421|     if pa.get("status") == "OK" and s1.get("status") == "OK":
  422|         disagreement["primary_verdict_flips"] = bool(
  423|             pa["crosses_zero"] != s1["crosses_zero"]
  424|         )
  425|     (out / "referent_disagreement.json").write_text(
  426|         json.dumps(disagreement, indent=2), encoding="utf-8"
  427|     )
  428|     results["referent_disagreement"] = disagreement
  429| 
  430|     (out / "metrics.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
  431| 
  432|     with (out / "ledger.jsonl").open("w", encoding="utf-8", newline="\n") as f:
  433|         for i in pop.violating:
  434|             f.write(json.dumps({
  435|                 "group": "VIOLATING",
  436|                 "timestamp": pop.bars[i].timestamp,
  437|                 "founding_ts": pop.bars[pop.founding[i]].timestamp,
  438|                 "swept_side": _swept_side(pop, i),
  439|                 "close_beyond_refA": _beyond(pop, i, "A", "close"),
  440|                 "close_beyond_refB": _beyond(pop, i, "B", "close"),
  441|                 "extend_beyond_refA": _beyond(pop, i, "A", "extend"),
  442|                 "bars_to_next_event": _duration_to_next_event(pop, i),
  443|             }, ensure_ascii=False) + "\n")
  444| 
  445|     (out / "run_manifest.json").write_text(json.dumps({
  446|         "prereg_path": PREREG_PATH,
  447|         "prereg_frozen_prefix_sha256": PREREG_SHA256,
  448|         "prereg_freeze_whole_file_sha256": PREREG_FREEZE_SHA256,
  449|         "corpus_path": pop.corpus_path,
  450|         "corpus_sha256": pop.corpus_sha256,
  451|         "active_version": get_active_version(),
  452|         # Provenance for the F-071 class: the committed repo is not always the running
  453|         # system. Pin the resolver source this run actually executed against.
  454|         "resolver_source_sha256": _sha256_file(
  455|             Path(__file__).resolve().parents[2] / "features" / "crt_state_resolver.py"
  456|         ),
  457|         "instrument": instrument,
  458|         "alpha_primary": ALPHA_PRIMARY,
  459|         "alpha_secondary_bonferroni": ALPHA_SECONDARY,
  460|         "n_min_per_group": N_MIN_PER_GROUP,
  461|         "block_bars": BLOCK_BARS,
  462|         "n_boot": N_BOOT,
  463|         "economic_claims_allowed": False,
  464|         "promise_rung_max_claim": "PL-0",
  465|     }, indent=2), encoding="utf-8")
  466| 
  467|     return results

### research.rc003_distinct_object.driver:frozen_prefix_sha256  (src/research/rc003_distinct_object/driver.py:77-82)
   77| def frozen_prefix_sha256(path: str | Path = PREREG_PATH) -> str:
   78|     """sha256 of the immutable part of the pre-registration: everything up to and including
   79|     the section-12 append-only marker. Appending a result must not change this."""
   80|     text = Path(path).read_text(encoding="utf-8")
   81|     i = text.index(PREREG_FROZEN_MARKER) + len(PREREG_FROZEN_MARKER)
   82|     return hashlib.sha256(text[:i].encode("utf-8")).hexdigest()

### research.rc003_distinct_object.driver:build_populations  (src/research/rc003_distinct_object/driver.py:93-214)
   93| def build_populations(corpus: str | Path, instrument: str = "XAUUSD") -> Populations:
   94|     """Rebuild VIOLATING and CONTINUATION exactly as §3 declares."""
   95|     # CH-corpus-ssot (2026-10-08): bytes, identity and hash from the corpus SSOT.
   96|     from data_ingestion.corpus_store import load as corpus_load
   97| 
   98|     admitted = corpus_load(corpus, instrument)
   99|     corpus = Path(admitted.path)
  100|     corpus_sha = admitted.sha256
  101| 
  102|     df = admitted.frame()
  103|     df["timestamp"] = pd.to_datetime(df["timestamp"])
  104|     n_raw = len(df)
  105| 
  106|     enriched, _ = FeaturePipeline(df).run()
  107|     n = len(enriched)
  108|     dropped = n_raw - n
  109| 
  110|     cph = int(get_prod_section("backtest")["htf_candles_per_range"])
  111|     htf_ids = build_htf_id_timeline(n_raw, candles_per_htf=cph, instrument=instrument)[dropped:]
  112| 
  113|     cfg = load_prod_config_from_registry(get_active_version(), instrument)
  114|     atr_abs = enriched["atr"].to_numpy(float) * enriched["close"].to_numpy(float)
  115|     rng = enriched["high"].to_numpy(float) - enriched["low"].to_numpy(float)
  116|     body = np.abs(enriched["close"].to_numpy(float) - enriched["open"].to_numpy(float))
  117|     with np.errstate(divide="ignore", invalid="ignore"):
  118|         body_ratio = np.where(rng > 0, body / rng, 0.0)
  119|     qualifies = (
  120|         (rng >= cfg.atr_multiplier_min * atr_abs)
  121|         & (body >= cfg.atr_min_displacement * atr_abs)
  122|         & (body_ratio >= cfg.body_ratio_min)
  123|     )
  124| 
  125|     avail = [c for c in CANONICAL_FEATURES if c in enriched.columns]
  126|     for col in ("retest_flag", "displacement_flag", "rsi_state"):
  127|         if col not in enriched.columns:
  128|             enriched[col] = 0
  129| 
  130|     resolver = CRTStateResolver(instrument=instrument)
  131|     resolver.reset_counts()
  132|     resolver.reset_memory()
  133|     resolver.record_resolver_evidence = True  # RC-003 capture — read-only, decision-neutral
  134| 
  135|     o = enriched["open"].to_numpy(float)
  136|     h = enriched["high"].to_numpy(float)
  137|     lo = enriched["low"].to_numpy(float)
  138|     c = enriched["close"].to_numpy(float)
  139|     ts = enriched["timestamp"].astype(str).to_numpy()
  140| 
  141|     bars: list[Bar] = []
  142|     for i in range(n):
  143|         row = enriched.iloc[i]
  144|         fd = {k: row[k] for k in avail if k in row.index}
  145|         for col in ("retest_flag", "displacement_flag", "rsi_state"):
  146|             fd[col] = row[col]
  147|         resolver.last_resolver_evidence = None
  148|         try:
  149|             st = resolver.resolve(fd, timestamp=row["timestamp"], htf_id=htf_ids[i])
  150|         except Exception:
  151|             st = None
  152|         ev = resolver.last_resolver_evidence or {}
  153|         bars.append(
  154|             Bar(
  155|                 idx=i,
  156|                 timestamp=str(ts[i]),
  157|                 open=float(o[i]),
  158|                 high=float(h[i]),
  159|                 low=float(lo[i]),
  160|                 close=float(c[i]),
  161|                 state=st,
  162|                 sweep_sig=ev.get("sweep_sig"),
  163|                 range_h_ref=float(ev.get("range_h_ref", 0.0) or 0.0),
  164|                 range_l_ref=float(ev.get("range_l_ref", 0.0) or 0.0),
  165|                 feature_states=ev.get("feature_states", {}),
  166|             )
  167|         )
  168| 
  169|     # founding SWEEP bar = first bar of the contiguous SWEEP streak containing i
  170|     def founding_of(i: int) -> Optional[int]:
  171|         if bars[i].state != "SWEEP":
  172|             return None
  173|         j = i
  174|         while j > 0 and bars[j - 1].state == "SWEEP":
  175|             j -= 1
  176|         return j
  177| 
  178|     violating: list[int] = []
  179|     founding: dict[int, int] = {}
  180|     continuation: list[int] = []
  181|     for i in range(n):
  182|         if not bool(qualifies[i]):
  183|             continue
  184|         b = bars[i]
  185|         if b.state in ("DISPLACEMENT", "EXPANSION") and str(
  186|             b.feature_states.get("displacement_flag", "")
  187|         ) == "Displacement":
  188|             continuation.append(i)
  189|             continue
  190|         if b.state != "SWEEP":
  191|             continue
  192|         j = founding_of(i)
  193|         if j is None:
  194|             continue
  195|         sig = bars[j].sweep_sig
  196|         if not sig:
  197|             continue
  198|         implied = -1 if sig > 0 else 1  # +1 sell-side -> SHORT; -1 buy-side -> LONG
  199|         cdir = 1 if b.close > b.open else (-1 if b.close < b.open else 0)
  200|         if cdir == 0 or cdir == implied:
  201|             continue
  202|         violating.append(i)
  203|         founding[i] = j
  204| 
  205|     return Populations(
  206|         bars=bars,
  207|         violating=violating,
  208|         continuation=continuation,
  209|         founding=founding,
  210|         corpus_path=corpus.as_posix(),
  211|         corpus_sha256=corpus_sha,
  212|         n_raw=n_raw,
  213|         n_enriched=n,
  214|     )

### research.rc003_distinct_object.driver:_beyond  (src/research/rc003_distinct_object/driver.py:296-303)
  296| def _beyond(pop: Populations, i: int, referent: str, mode: str) -> Optional[int]:
  297|     ref = _ref_value(pop, i, referent)
  298|     side = _swept_side(pop, i)
  299|     if ref is None or side is None:
  300|         return None
  301|     b = pop.bars[i]
  302|     px = b.close if mode == "close" else (b.high if side > 0 else b.low)
  303|     return int(px > ref) if side > 0 else int(px < ref)

### research.rc003_distinct_object.driver:_ref_value  (src/research/rc003_distinct_object/driver.py:285-293)
  285| def _ref_value(pop: Populations, i: int, referent: str) -> Optional[float]:
  286|     j = pop.founding.get(i)
  287|     side = _swept_side(pop, i)
  288|     if j is None or side is None:
  289|         return None
  290|     if referent == "A":
  291|         v = pop.bars[j].range_h_ref if side > 0 else pop.bars[j].range_l_ref
  292|         return float(v) if v else None
  293|     return float(pop.bars[j].high if side > 0 else pop.bars[j].low)

### research.rc003_distinct_object.driver:_swept_side  (src/research/rc003_distinct_object/driver.py:274-282)
  274| def _swept_side(pop: Populations, i: int) -> Optional[int]:
  275|     """+1 = high side swept, -1 = low side swept, from the founding bar's sweep_sig."""
  276|     j = pop.founding.get(i)
  277|     if j is None:
  278|         return None
  279|     sig = pop.bars[j].sweep_sig
  280|     if not sig:
  281|         return None
  282|     return 1 if sig > 0 else -1  # +1 sell-side == HIGH swept

### research.rc003_distinct_object.driver:_control_beyond  (src/research/rc003_distinct_object/driver.py:306-321)
  306| def _control_beyond(pop: Populations, i: int, referent: str, mode: str) -> Optional[int]:
  307|     """CONTINUATION bars have no founding streak of their own by construction; the control
  308|     asks the mirror question — did the bar leave the OTHER side of the same reference?
  309|     Reference is taken from the bar's own frozen range bounds (referent A) or its own
  310|     extremes (referent B), with side = the candle's own direction."""
  311|     b = pop.bars[i]
  312|     side = 1 if b.close > b.open else -1
  313|     if referent == "A":
  314|         v = b.range_h_ref if side > 0 else b.range_l_ref
  315|         ref = float(v) if v else None
  316|     else:
  317|         ref = float(b.high if side > 0 else b.low)
  318|     if ref is None:
  319|         return None
  320|     px = b.close if mode == "close" else (b.high if side > 0 else b.low)
  321|     return int(px > ref) if side > 0 else int(px < ref)

### research.rc003_distinct_object.driver:block_bootstrap_prop_diff  (src/research/rc003_distinct_object/driver.py:220-268)
  220| def block_bootstrap_prop_diff(
  221|     a_flags: list[tuple[int, int]],
  222|     b_flags: list[tuple[int, int]],
  223|     *,
  224|     key: str,
  225|     n_boot: int = N_BOOT,
  226|     alpha: float = ALPHA_PRIMARY,
  227|     block: int = BLOCK_BARS,
  228| ) -> dict[str, Any]:
  229|     """Block bootstrap on (bar_index, 0/1) pairs. Resamples whole blocks, not bars,
  230|     so clustered events do not inflate confidence. Returns the proportion difference
  231|     (a - b) with its CI, plus the measured effective n for each group."""
  232|     rng = np.random.default_rng(seed_from_key(key))
  233| 
  234|     def blocks(flags):
  235|         d: dict[int, list[int]] = {}
  236|         for idx, v in flags:
  237|             d.setdefault(idx // block, []).append(v)
  238|         return list(d.values())
  239| 
  240|     ba, bb = blocks(a_flags), blocks(b_flags)
  241|     if not ba or not bb:
  242|         raise ValueError("block_bootstrap_prop_diff: empty group")
  243| 
  244|     def resample(bl):
  245|         pick = rng.integers(0, len(bl), len(bl))
  246|         vals = [v for k in pick for v in bl[k]]
  247|         return float(np.mean(vals)) if vals else float("nan")
  248| 
  249|     diffs = np.array([resample(ba) - resample(bb) for _ in range(n_boot)])
  250|     diffs = diffs[~np.isnan(diffs)]
  251|     lo, hi = np.percentile(diffs, [100 * alpha / 2, 100 * (1 - alpha / 2)])
  252| 
  253|     pa = float(np.mean([v for _, v in a_flags]))
  254|     pb = float(np.mean([v for _, v in b_flags]))
  255|     return {
  256|         "p_a": pa,
  257|         "p_b": pb,
  258|         "diff": pa - pb,
  259|         "ci_lo": float(lo),
  260|         "ci_hi": float(hi),
  261|         "crosses_zero": bool(lo <= 0.0 <= hi),
  262|         "n_a_raw": len(a_flags),
  263|         "n_b_raw": len(b_flags),
  264|         "n_a_eff_blocks": len(ba),
  265|         "n_b_eff_blocks": len(bb),
  266|         "block_bars": block,
  267|         "alpha": alpha,
  268|     }
STUBS (callees outside this flow - signature + first docstring line only)
- research.rc003_distinct_object.driver:_duration_to_next_event  src/research/rc003_distinct_object/driver.py:324  `def _duration_to_next_event(pop: Populations, i: int, horizon: int = 500) -> Optional[int]:`  - S3 — bars until the next liquidity_sweep or break_of_structure.
- config_layer.production_config:get_active_version  src/config_layer/production_config.py:61  `def get_active_version() -> str:`  - Read version from ACTIVE_VERSION pointer file. Raises RuntimeError if missing/empty.
- research.rc003_distinct_object.driver:_sha256_file  src/research/rc003_distinct_object/driver.py:85  `def _sha256_file(p: Path) -> str:`
- data_ingestion.corpus_store:load  src/data_ingestion/corpus_store.py:707  `def load(`  - Return THE authoritative corpus for `path` (see the block comment above).
- features.feature_pipeline:FeaturePipeline.__init__  src/features/feature_pipeline.py:443  `def __init__(`
- config_layer.production_config:get_prod_section  src/config_layer/production_config.py:490  `def get_prod_section(section: str, version: Optional[str] = None) -> dict:`  - Return a raw dict section from the production config JSON.
- features.crt_state_resolver:build_htf_id_timeline  src/features/crt_state_resolver.py:2472  `def build_htf_id_timeline(`  - Build per-bar HTF window ids using the engine's HTFBuilder semantics.
- config_layer.production_config:load_prod_config_from_registry  src/config_layer/production_config.py:337  `def load_prod_config_from_registry(`  - Load a versioned config from the production registry and build a CRTConfig.
- features.crt_state_resolver:CRTStateResolver.__init__  src/features/crt_state_resolver.py:399  `def __init__(`
- features.crt_state_resolver:CRTStateResolver.reset_counts  src/features/crt_state_resolver.py:602  `def reset_counts(self) -> None:`  - Reset per-state counts without clearing memory.
- features.crt_state_resolver:CRTStateResolver.reset_memory  src/features/crt_state_resolver.py:606  `def reset_memory(self) -> None:`  - Reset state memory to initial (RANGE, no pending).
- research.measurement.bootstrap:seed_from_key  src/research/measurement/bootstrap.py:30  `def seed_from_key(key: str) -> int:`  - Stable 32-bit seed from a string key. Mirrors qualification._seed_for.

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.frame[2], ?.sha256[2], blocks, resample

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


============================== PACKET B-0332 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0332 (tier B) - root research.regime_conditioning:RegimeConfig.from_file
- Intended behaviour (spec):
  [research.regime_conditioning] (authority: src/research/regime_conditioning.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - regime_conditioning.py — Program 4 conditioning harness (the only new measurement).
  - Tests whether a NON-DIRECTIONAL target (volatility regime) carries economic value by **conditioning a directional consumer** on the regime label at its entry bar, and asking whether any regime cell clears the UNCHANGED M4 gate while beating the pre-registered controls. It adds NO new oracle: it partitions a consumer's `forward_walk` Outcomes and runs each cell through `research.qualification` (evaluate_pre_bh / benjamini_hochberg / finalize) VERBATIM — i.e. Program 4 competes in Program 1's court.
  - The regime claim's significance is a LABEL-PERMUTATION test (not a point comparison): the statistic is `S = max over regimes of (cell_E − unconditioned_E)` (the best concentration of edge into a regime), and the null is `S` recomputed over many seeded random/shuffled relabelings. This honestly handles "one of three cells might get lucky" — the null maxes over regimes too — and prevents a consumer's unconditioned edge from masquerading as a regime edge. The lagged-regime control separates persistence from forecast skill (REGIME_REDUNDANT).
  - See docs/research-readiness/program-4-nondirectional-preregistration.md. Grants no authority (§6.5): a positive result is information → shadow, never production weight.
  - PROGRAM 4B EXTENSION (additive, backward-compatible): `evaluate_scope()` accepts an optional trailing `current_level_series` argument (default `None`, preserving Program 4's original behavior byte-for-byte at every existing call site — see `test_evaluate_scope_without_current_level_series_matches_pre_4b_behavior` in `tests/test_regime_conditioning.py`). When supplied, `label_series` is understood to carry a PREDICTED regime (e.g. `interpreters.regime_observer.MarkovRegimeForecaster.forecast_series`) rather than the contemporaneous one, and a 5th control — `_within_tercile_relabeler` — is activ
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): RegimeConfig.from_file -> RegimeConfig.from_dict -> _real_label_of [i] -> _random_relabeler [i] -> _shuffled_relabeler [i] -> _within_tercile_relabeler [i] -> _consumer_verdict [i]
- Called from: research.regime_conditioning:evaluate_scope
KNOWN (already recorded - do NOT re-report these):
- F-031: Governance caught an overclaim before repository contamination (Program-4 rollup E-001E)
- F-030: Contemporaneous volatility-regime LEVEL conditioning is economically non-consumable in spot directional architectures
- F-043: A forward Markov P^H regime-transition forecast is REDUNDANT with the current vol level and persistence — Program 4b CLOSED

CODE (only these functions are under review; STUBS are context only)
### research.regime_conditioning:RegimeConfig.from_dict  (src/research/regime_conditioning.py:76-92)
   76|     def from_dict(cls, d: dict) -> "RegimeConfig":
   77|         r = require_section(d, "regime", consumer="RegimeConfig")
   78|         k = require_all(
   79|             r,
   80|             ["atr_period", "tercile_window", "lag_k", "min_cell_samples",
   81|              "harmful_margin", "redundant_tol", "null_relabelings"],
   82|             section_name="regime", consumer="RegimeConfig",
   83|         )
   84|         return cls(
   85|             atr_period=int(k["atr_period"]),
   86|             tercile_window=int(k["tercile_window"]),
   87|             lag_k=int(k["lag_k"]),
   88|             min_cell_samples=int(k["min_cell_samples"]),
   89|             harmful_margin=float(k["harmful_margin"]),
   90|             redundant_tol=float(k["redundant_tol"]),
   91|             null_relabelings=int(k["null_relabelings"]),
   92|         )

### research.regime_conditioning:_random_relabeler  (src/research/regime_conditioning.py:163-183)
  163| def _random_relabeler(universe, tag: str):
  164|     """iid draw from each instrument's empirical regime marginal (seeded by `tag`)."""
  165|     import random
  166|     plans: dict[str, list[str]] = {}
  167|     for inst in sorted(universe):
  168|         labels = [real for _o, real in universe[inst]]
  169|         n = len(labels)
  170|         counts = [labels.count(g) for g in REGIMES]
  171|         rng = random.Random(_seed_for(f"{tag}:{inst}:random"))
  172|         draws: list[str] = []
  173|         for _ in range(n):
  174|             x = rng.random() * (n if n else 1)
  175|             acc, pick = 0, REGIMES[-1]
  176|             for g, c in zip(REGIMES, counts):
  177|                 acc += c
  178|                 if x < acc:
  179|                     pick = g
  180|                     break
  181|             draws.append(pick)
  182|         plans[inst] = draws
  183|     return lambda inst, pos, o, real: plans[inst][pos]

### research.regime_conditioning:_shuffled_relabeler  (src/research/regime_conditioning.py:186-195)
  186| def _shuffled_relabeler(universe, tag: str):
  187|     """Seeded permutation of each instrument's real labels (exact marginal counts kept)."""
  188|     import random
  189|     plans: dict[str, list[str]] = {}
  190|     for inst in sorted(universe):
  191|         labels = [real for _o, real in universe[inst]]
  192|         rng = random.Random(_seed_for(f"{tag}:{inst}:shuffled"))
  193|         rng.shuffle(labels)
  194|         plans[inst] = labels
  195|     return lambda inst, pos, o, real: plans[inst][pos]

### research.regime_conditioning:_within_tercile_relabeler  (src/research/regime_conditioning.py:207-242)
  207| def _within_tercile_relabeler(
  208|     universe: dict[str, list[tuple[Outcome, str]]],
  209|     current_level_series: dict[str, list[str | None]],
  210|     tag: str,
  211| ):
  212|     """Program 4b's 5th control (stratified shuffle). Groups each instrument's entries by
  213|     their CURRENT vol-tercile level at entry_index (from `current_level_series` — e.g.
  214|     RegimeLabeler's contemporaneous S_t, NOT the predicted label under test), then
  215|     seeded-shuffles the label under test only WITHIN each current-level group. This
  216|     preserves the current-level marginal exactly while destroying any genuine
  217|     transition-forecast information — isolating whether an apparent uplift is really just
  218|     the (already-falsified, F-030) LEVEL signal reappearing under the predicted label's name."""
  219|     import random
  220|     plans: dict[str, list[str]] = {}
  221|     for inst in sorted(universe):
  222|         pairs = universe[inst]                       # [(outcome, label_under_test), ...]
  223|         series = current_level_series.get(inst, [])
  224|         labels = [lab for _o, lab in pairs]
  225|         out: list[str] = [None] * len(labels)         # type: ignore[list-item]
  226| 
  227|         buckets: dict[str | None, list[int]] = {g: [] for g in REGIMES}
  228|         buckets[None] = []
  229|         for pos, (o, _lab) in enumerate(pairs):
  230|             idx = o.signal.entry_index
  231|             cur = series[idx] if 0 <= idx < len(series) else None
  232|             buckets[cur].append(pos)
  233| 
  234|         rng = random.Random(_seed_for(f"{tag}:{inst}:within_tercile"))
  235|         for cur in list(REGIMES) + [None]:
  236|             positions = buckets[cur]
  237|             bucket_labels = [labels[p] for p in positions]
  238|             rng.shuffle(bucket_labels)
  239|             for p, lab in zip(positions, bucket_labels):
  240|                 out[p] = lab
  241|         plans[inst] = out
  242|     return lambda inst, pos, o, real: plans[inst][pos]

### research.regime_conditioning:_consumer_verdict  (src/research/regime_conditioning.py:267-292)
  267| def _consumer_verdict(
  268|     *,
  269|     has_exploitable: bool,
  270|     all_insufficient: bool,
  271|     redundant: bool,
  272|     n_harmful: int,
  273|     n_beneficial: int,
  274| ) -> str:
  275|     """Roll a consumer's per-cell results up to a single verdict (E-001E invariant).
  276| 
  277|     Pure function of the rollup inputs so the precedence can be tested behaviorally
  278|     (see tests/governance/test_epistemic_invariants.py). The `all_insufficient` guard
  279|     MUST precede the harmful check: a consumer whose every cell failed the sample gate
  280|     is UNDERPOWERED, so its sign-counts are noise and must report REGIME_INSUFFICIENT,
  281|     never REGIME_HARMFUL/INFORMATIONAL (the spine-throughput case, F-019/F-022). This is
  282|     the v1.1->v1.2 fix that closed F-030 — removing the guard re-opens the overclaim.
  283|     """
  284|     if has_exploitable:
  285|         return "REGIME_EXPLOITABLE"
  286|     if all_insufficient:
  287|         return "REGIME_INSUFFICIENT"
  288|     if redundant:
  289|         return "REGIME_REDUNDANT"
  290|     if n_harmful > n_beneficial and n_harmful > 0:
  291|         return "REGIME_HARMFUL"
  292|     return "REGIME_INFORMATIONAL"
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.strict_config:require_section  src/config_layer/strict_config.py:130  `def require_section(`  - Return the nested section ``cfg[name]``; absent or non-mapping fails closed.
- config_layer.strict_config:require_all  src/config_layer/strict_config.py:109  `def require_all(`  - Return ``{key: section[key]}`` for every key; raise once listing ALL absent keys.
- research.qualification:_seed_for  src/research/qualification.py:157  `def _seed_for(name: str) -> int:`
TRIVIAL (omitted, <= 4 lines): RegimeConfig.from_file, _real_label_of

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


============================== PACKET B-0333 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0333 (tier B) - root research.regime_conditioning:evaluate_scope
- Intended behaviour (spec):
  [research.regime_conditioning] (authority: src/research/regime_conditioning.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - regime_conditioning.py — Program 4 conditioning harness (the only new measurement).
  - Tests whether a NON-DIRECTIONAL target (volatility regime) carries economic value by **conditioning a directional consumer** on the regime label at its entry bar, and asking whether any regime cell clears the UNCHANGED M4 gate while beating the pre-registered controls. It adds NO new oracle: it partitions a consumer's `forward_walk` Outcomes and runs each cell through `research.qualification` (evaluate_pre_bh / benjamini_hochberg / finalize) VERBATIM — i.e. Program 4 competes in Program 1's court.
  - The regime claim's significance is a LABEL-PERMUTATION test (not a point comparison): the statistic is `S = max over regimes of (cell_E − unconditioned_E)` (the best concentration of edge into a regime), and the null is `S` recomputed over many seeded random/shuffled relabelings. This honestly handles "one of three cells might get lucky" — the null maxes over regimes too — and prevents a consumer's unconditioned edge from masquerading as a regime edge. The lagged-regime control separates persistence from forecast skill (REGIME_REDUNDANT).
  - See docs/research-readiness/program-4-nondirectional-preregistration.md. Grants no authority (§6.5): a positive result is information → shadow, never production weight.
  - PROGRAM 4B EXTENSION (additive, backward-compatible): `evaluate_scope()` accepts an optional trailing `current_level_series` argument (default `None`, preserving Program 4's original behavior byte-for-byte at every existing call site — see `test_evaluate_scope_without_current_level_series_matches_pre_4b_behavior` in `tests/test_regime_conditioning.py`). When supplied, `label_series` is understood to carry a PREDICTED regime (e.g. `interpreters.regime_observer.MarkovRegimeForecaster.forecast_series`) rather than the contemporaneous one, and a 5th control — `_within_tercile_relabeler` — is activ
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): evaluate_scope -> _labeled_universe -> _uncond_E -> _expectancy -> _cells -> _best_concentration -> _label_permutation_p -> _lagged_relabeler
- Called from: scripts.research.qualify_regime_conditioning:_run_family, scripts.research.qualify_regime_transition:_run_family
KNOWN (already recorded - do NOT re-report these):
- F-031: Governance caught an overclaim before repository contamination (Program-4 rollup E-001E)
- F-030: Contemporaneous volatility-regime LEVEL conditioning is economically non-consumable in spot directional architectures
- F-043: A forward Markov P^H regime-transition forecast is REDUNDANT with the current vol level and persistence — Program 4b CLOSED

CODE (only these functions are under review; STUBS are context only)
### research.regime_conditioning:evaluate_scope  (src/research/regime_conditioning.py:296-489)
  296| def evaluate_scope(
  297|     consumers: dict[str, dict[str, list[Outcome]]],
  298|     controls: dict[str, dict[str, list[Outcome]]],
  299|     label_series: dict[str, list[str | None]],
  300|     qcfg: QualConfig,
  301|     cost: CostModel,
  302|     rcfg: RegimeConfig,
  303|     scope_instruments: list[str],
  304|     current_level_series: dict[str, list[str | None]] | None = None,
  305| ) -> dict:
  306|     """Run the full 3×3 cross-matrix (consumers × regimes) for one scope, single pass.
  307|     M4 gate verdicts use cohort BH across all real cells; the *regime* significance is the
  308|     label-permutation test. Returns a deterministic, byte-comparable dict (no wall-clock).
  309| 
  310|     `current_level_series` (Program 4b only, default None): when supplied, activates the
  311|     within-tercile-shuffle 5th control (see module docstring) — omitting it reproduces
  312|     Program 4's original behavior exactly."""
  313|     agg = EdgeAggregator()
  314| 
  315|     # Winning directional control over this scope (== qualify_majors semantics) — reused
  316|     # for gate-4 (beats-control) and gate-6 (permutation).
  317|     win_name, win_rrs, win_exp = "none", [], _NEG_INF
  318|     for name in sorted(controls):
  319|         per = {i: controls[name].get(i, []) for i in scope_instruments}
  320|         rrs: list[float] = []
  321|         for outs in per.values():
  322|             rrs.extend(_net_rrs(outs, cost))
  323|         rep = agg.aggregate(name, sorted(scope_instruments),
  324|                             [o for outs in per.values() for o in outs], cost_model=cost)
  325|         if rep.expectancy_rr > win_exp:
  326|             win_name, win_rrs, win_exp = name, rrs, rep.expectancy_rr
  327|     if win_exp == _NEG_INF:
  328|         win_name, win_rrs, win_exp = "none", [], 0.0
  329| 
  330|     pre: dict[str, dict] = {}
  331|     bh_inputs: dict[str, float] = {}
  332| 
  333|     for consumer in sorted(consumers):
  334|         per_inst = {i: consumers[consumer].get(i, []) for i in scope_instruments}
  335|         universe = _labeled_universe(per_inst, label_series)
  336|         uncond_E = _uncond_E(universe, cost)
  337| 
  338|         real_cells = _cells(universe, _real_label_of)
  339|         real_arg, S_real = _best_concentration(real_cells, uncond_E, cost, rcfg.min_cell_samples)
  340|         p_label, null_p95 = _label_permutation_p(universe, uncond_E, S_real, cost, rcfg, consumer)
  341| 
  342|         # Lagged control: best concentration under a STALE regime, own baseline.
  343|         lag_cells = _cells(universe, _lagged_relabeler(label_series, rcfg.lag_k))
  344|         lag_flat = [o for g in REGIMES for outs in lag_cells[g].values() for o in outs]
  345|         lag_uncond_E = _expectancy(lag_flat, cost)
  346|         _lag_arg, S_lagged = _best_concentration(lag_cells, lag_uncond_E, cost, rcfg.min_cell_samples)
  347| 
  348|         # Within-tercile-shuffle control (Program 4b's 5th control, only when a current-level
  349|         # series is supplied — None here reproduces Program 4's original behavior exactly).
  350|         S_within_tercile = None
  351|         if current_level_series is not None:
  352|             wt_cells = _cells(universe, _within_tercile_relabeler(universe, current_level_series, consumer))
  353|             wt_flat = [o for g in REGIMES for outs in wt_cells[g].values() for o in outs]
  354|             wt_uncond_E = _expectancy(wt_flat, cost)
  355|             _wt_arg, S_within_tercile = _best_concentration(wt_cells, wt_uncond_E, cost, rcfg.min_cell_samples)
  356| 
  357|         # M4 gate per real cell (cohort BH applied after, across all cells in the scope).
  358|         states, cell_E = {}, {}
  359|         for g in REGIMES:
  360|             per_g = {i: real_cells[g].get(i, []) for i in scope_instruments}
  361|             flat = [o for outs in per_g.values() for o in outs]
  362|             rep = agg.aggregate(f"{consumer}|{g}", sorted(scope_instruments), flat, cost_model=cost)
  363|             st = evaluate_pre_bh(rep, per_g, win_name, win_rrs, win_exp, qcfg, cost)
  364|             states[g] = st
  365|             cell_E[g] = _expectancy(flat, cost)
  366|             if st.passed_1_to_6:
  367|                 bh_inputs[f"{consumer}|{g}"] = st.p_value
  368| 
  369|         pre[consumer] = {
  370|             "states": states, "cell_E": cell_E, "uncond_E": uncond_E,
  371|             "real_arg": real_arg, "S_real": S_real, "p_label": p_label,
  372|             "null_p95": null_p95, "S_lagged": S_lagged, "lag_uncond_E": lag_uncond_E,
  373|             "S_within_tercile": S_within_tercile,
  374|         }
  375| 
  376|     bh_survivors = benjamini_hochberg(bh_inputs, qcfg.significance_alpha)
  377| 
  378|     consumers_out: dict[str, dict] = {}
  379|     scope_exploitable = False
  380|     for consumer in sorted(pre):
  381|         p = pre[consumer]
  382|         uncond_E = p["uncond_E"]
  383|         S_real = p["S_real"]
  384|         # Regime significance + persistence guard (consumer-level).
  385|         beats_nulls = (S_real != _NEG_INF and S_real > 0.0
  386|                        and p["p_label"] <= qcfg.significance_alpha)
  387|         redundant_lagged = beats_nulls and (p["S_lagged"] >= S_real - rcfg.redundant_tol)
  388|         s_wt = p.get("S_within_tercile")
  389|         redundant_within_tercile = bool(
  390|             beats_nulls and s_wt is not None and s_wt != _NEG_INF
  391|             and s_wt >= S_real - rcfg.redundant_tol
  392|         )
  393|         # Combined: an edge redundant with EITHER a stale regime (persistence, F-030's
  394|         # lagged check) OR the current vol level (Program 4b's within-tercile check) is not
  395|         # genuine transition-forecast skill. Old callers (current_level_series=None) get
  396|         # redundant == redundant_lagged exactly, i.e. byte-identical to pre-4b behavior.
  397|         redundant = redundant_lagged or redundant_within_tercile
  398| 
  399|         cells_out = {}
  400|         n_harmful = n_beneficial = 0
  401|         for g in REGIMES:
  402|             final = finalize(p["states"][g], bh_survivors, qcfg)
  403|             cell_E_g = p["cell_E"][g]
  404|             uplift = cell_E_g - uncond_E
  405|             harmful = cell_E_g < (uncond_E - rcfg.harmful_margin)
  406|             beneficial = uplift > 0.0
  407|             if harmful:
  408|                 n_harmful += 1
  409|             if beneficial and final.n >= rcfg.min_cell_samples:
  410|                 n_beneficial += 1
  411|             # A cell is exploitable iff it is the best real cell AND it clears M4 AND the
  412|             # regime labeling beats the null distribution AND it isn't mere persistence.
  413|             exploitable = (g == p["real_arg"] and final.verdict == "PROMOTE"
  414|                            and beats_nulls and not redundant)
  415|             if exploitable:
  416|                 scope_exploitable = True
  417|             cells_out[g] = {
  418|                 "n": final.n,
  419|                 "expectancy_rr": final.expectancy_rr,
  420|                 "profit_factor": final.profit_factor,
  421|                 "p_value": final.p_value,
  422|                 "gate_verdict": final.verdict,
  423|                 "reject_reasons": final.reject_reasons,
  424|                 "uplift_real": round(uplift, 6),
  425|                 "harmful": harmful,
  426|                 "is_best_cell": g == p["real_arg"],
  427|                 "cell_verdict": "REGIME_EXPLOITABLE" if exploitable else (
  428|                     "REGIME_INSUFFICIENT" if final.verdict == "INSUFFICIENT" else (
  429|                         "REGIME_HARMFUL" if harmful else "REGIME_INFORMATIONAL")),
  430|             }
  431| 
  432|         # Roll the per-cell results up to a consumer verdict. The all_insufficient guard
  433|         # (underpowered consumer -> REGIME_INSUFFICIENT, not HARMFUL) lives inside the pure
  434|         # _consumer_verdict helper so the E-001E invariant is behaviorally testable. F-019/F-022.
  435|         all_insufficient = all(cells_out[g]["gate_verdict"] == "INSUFFICIENT" for g in REGIMES)
  436|         verdict = _consumer_verdict(
  437|             has_exploitable=any(
  438|                 c["cell_verdict"] == "REGIME_EXPLOITABLE" for c in cells_out.values()
  439|             ),
  440|             all_insufficient=all_insufficient,
  441|             redundant=redundant,
  442|             n_harmful=n_harmful,
  443|             n_beneficial=n_beneficial,
  444|         )
  445| 
  446|         consumer_out = {
  447|             "verdict": verdict,
  448|             "unconditioned_E": round(uncond_E, 6),
  449|             "best_regime": p["real_arg"],
  450|             "S_real": None if S_real == _NEG_INF else round(S_real, 6),
  451|             "p_label": round(p["p_label"], 6),
  452|             "null_p95": round(p["null_p95"], 6),
  453|             "S_lagged": None if p["S_lagged"] == _NEG_INF else round(p["S_lagged"], 6),
  454|             "beats_nulls": beats_nulls,
  455|             "redundant": redundant,
  456|             "cells": cells_out,
  457|         }
  458|         # Program 4b fields are only ADDED to the dict when the extension is active, so a
  459|         # call without current_level_series (every existing Program 4 call site) produces a
  460|         # JSON body with the exact same key set as before this change — byte-identical,
  461|         # protecting F-030's already-registered artifact reproducibility.
  462|         if current_level_series is not None:
  463|             consumer_out["S_within_tercile"] = (
  464|                 None if s_wt is None or s_wt == _NEG_INF else round(s_wt, 6)
  465|             )
  466|             consumer_out["redundant_lagged"] = redundant_lagged
  467|             consumer_out["redundant_within_tercile"] = redundant_within_tercile
  468|         consumers_out[consumer] = consumer_out
  469| 
  470|     if scope_exploitable:
  471|         scope_verdict = "REGIME_EXPLOITABLE"
  472|     else:
  473|         verdicts = {c["verdict"] for c in consumers_out.values()}
  474|         # Precedence: an informative verdict dominates INSUFFICIENT (an underpowered consumer
  475|         # shouldn't mask a real signal from another consumer in the same scope).
  476|         scope_verdict = next(
  477|             (v for v in ("REGIME_HARMFUL", "REGIME_REDUNDANT", "REGIME_INFORMATIONAL",
  478|                          "REGIME_INSUFFICIENT") if v in verdicts),
  479|             "REGIME_INFORMATIONAL")
  480| 
  481|     return {
  482|         "conditioning_version": CONDITIONING_VERSION,
  483|         "winning_control": win_name,
  484|         "winning_control_exp": round(win_exp, 6),
  485|         "lag_k": rcfg.lag_k,
  486|         "null_relabelings": rcfg.null_relabelings,
  487|         "scope_verdict": scope_verdict,
  488|         "consumers": consumers_out,
  489|     }

### research.regime_conditioning:_labeled_universe  (src/research/regime_conditioning.py:105-122)
  105| def _labeled_universe(
  106|     per_instrument: dict[str, list[Outcome]],
  107|     label_series: dict[str, list[str | None]],
  108| ) -> dict[str, list[tuple[Outcome, str]]]:
  109|     """Per instrument, the (outcome, real_label) pairs whose entry-bar regime is defined.
  110|     This labeled subset is the apples-to-apples universe — cells AND the unconditioned
  111|     baseline are computed over it; unlabeled-warmup bars are excluded from both."""
  112|     out: dict[str, list[tuple[Outcome, str]]] = {}
  113|     for inst in sorted(per_instrument):
  114|         series = label_series.get(inst, [])
  115|         pairs: list[tuple[Outcome, str]] = []
  116|         for o in per_instrument[inst]:
  117|             idx = o.signal.entry_index
  118|             lab = series[idx] if 0 <= idx < len(series) else None
  119|             if lab is not None:
  120|                 pairs.append((o, lab))
  121|         out[inst] = pairs
  122|     return out

### research.regime_conditioning:_cells  (src/research/regime_conditioning.py:125-135)
  125| def _cells(universe: dict[str, list[tuple[Outcome, str]]],
  126|            label_of: Callable[[str, int, Outcome, str], str | None]) -> dict[str, dict[str, list[Outcome]]]:
  127|     """Partition the labeled universe into {regime: {instrument: [outcomes]}} via a relabel
  128|     function. Outcomes whose relabel is None are dropped (used by the lagged control)."""
  129|     cells: dict[str, dict[str, list[Outcome]]] = {g: {} for g in REGIMES}
  130|     for inst in sorted(universe):
  131|         for pos, (o, real) in enumerate(universe[inst]):
  132|             g = label_of(inst, pos, o, real)
  133|             if g in cells:
  134|                 cells[g].setdefault(inst, []).append(o)
  135|     return cells

### research.regime_conditioning:_best_concentration  (src/research/regime_conditioning.py:143-155)
  143| def _best_concentration(cells: dict[str, dict[str, list[Outcome]]], baseline_E: float,
  144|                         cost: CostModel, min_n: int) -> tuple[str | None, float]:
  145|     """Statistic S = max over regimes of (cell_E − baseline_E), over cells with >= min_n
  146|     samples. Returns (argmax_regime, S); (None, -inf) if no cell qualifies."""
  147|     best_g, best = None, _NEG_INF
  148|     for g in REGIMES:
  149|         flat = [o for outs in cells[g].values() for o in outs]
  150|         if len(flat) < min_n:
  151|             continue
  152|         uplift = _expectancy(flat, cost) - baseline_E
  153|         if uplift > best:
  154|             best_g, best = g, uplift
  155|     return best_g, best

### research.regime_conditioning:_label_permutation_p  (src/research/regime_conditioning.py:245-264)
  245| def _label_permutation_p(universe, uncond_E: float, S_real: float, cost: CostModel,
  246|                          rcfg: RegimeConfig, consumer: str) -> tuple[float, float]:
  247|     """Label-permutation test: P(S_null >= S_real) where the null draws random + shuffled
  248|     relabelings. Returns (p_value, null_p95). p=1.0 if S_real is -inf (no qualifying cell)."""
  249|     if S_real == _NEG_INF:
  250|         return 1.0, 0.0
  251|     nulls: list[float] = []
  252|     for b in range(rcfg.null_relabelings):
  253|         for scheme in (_random_relabeler, _shuffled_relabeler):
  254|             cells = _cells(universe, scheme(universe, f"{consumer}:{b}"))
  255|             nulls.append(_best_concentration(cells, uncond_E, cost, rcfg.min_cell_samples)[1])
  256|     finite = [s for s in nulls if s != _NEG_INF]
  257|     ge = sum(1 for s in nulls if s >= S_real)
  258|     p = (ge + 1) / (len(nulls) + 1)
  259|     if finite:
  260|         k = max(0, min(len(finite) - 1, int(round(0.95 * (len(finite) - 1)))))
  261|         null_p95 = sorted(finite)[k]
  262|     else:
  263|         null_p95 = 0.0
  264|     return p, null_p95

### research.regime_conditioning:_lagged_relabeler  (src/research/regime_conditioning.py:198-204)
  198| def _lagged_relabeler(label_series: dict[str, list[str | None]], lag_k: int):
  199|     """Regime at entry_index − lag_k (None if out of range / unlabeled)."""
  200|     def label_of(inst, pos, o, real):
  201|         series = label_series.get(inst, [])
  202|         j = o.signal.entry_index - lag_k
  203|         return series[j] if 0 <= j < len(series) else None
  204|     return label_of
STUBS (callees outside this flow - signature + first docstring line only)
- research.qualification:_net_rrs  src/research/qualification.py:69  `def _net_rrs(outcomes: list[Outcome], cost: CostModel) -> list[float]:`  - Net every outcome's gross R by `cost`. `exit_kind`/`direction` are passed only to a
- research.regime_conditioning:_within_tercile_relabeler  src/research/regime_conditioning.py:207  `def _within_tercile_relabeler(`  - Program 4b's 5th control (stratified shuffle). Groups each instrument's entries by
- research.qualification:evaluate_pre_bh  src/research/qualification.py:182  `def evaluate_pre_bh(`  - Run gates 1–6 for one hypothesis (short-circuit on first failure).
- research.qualification:benjamini_hochberg  src/research/qualification.py:144  `def benjamini_hochberg(pvalues: dict[str, float], alpha: float) -> set[str]:`  - Return the set of names whose p-values survive BH FDR control at `alpha`.
- research.qualification:finalize  src/research/qualification.py:241  `def finalize(state: _GateState, bh_survivors: set[str], qcfg: QualConfig) -> EdgeReport:`  - Apply gate 7 (cohort BH) and produce the verdict-filled EdgeReport.
- research.regime_conditioning:_consumer_verdict  src/research/regime_conditioning.py:267  `def _consumer_verdict(`  - Roll a consumer's per-cell results up to a single verdict (E-001E invariant).
TRIVIAL (omitted, <= 4 lines): _uncond_E, _expectancy

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.aggregate[2], research.measurement.metrics.EdgeAggregator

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

