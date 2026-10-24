
============================== PACKET B-0196 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0196 (tier B) - root research.evidence.asymmetry_contract:main
- Intended behaviour (spec):
  [research.measurement] (authority: forward_walk.py / metrics.py / trade_lifecycle_engine.py module docstrings; F-022, F-082, F-088)
  - forward_walk receives ONLY bars strictly after the signal entry bar; every supplied bar must have .index > signal.entry_index or ValueError (no lookahead).
  - Tie-break when one bar touches both trailing stop and TP: the stop (SL) wins, unless the stop has already trailed past TP, in which case TP is honoured. Effective tie-break is SL-FIRST (F-088).
  - forward_walk is GROSS geometry; with AdverseFill (SEM-016) a stop gapped through fills at the adverse price (worse than -1R), default behaviour (no AdverseFill) stays bit-identical (F-082).
  - EdgeAggregator computes only measurable fields (win rate, profit factor, expectancy, MFE/MAE, continuation, time-to-failure, drawdown) from Outcomes; it is quarantined research telemetry and must not feed promotion/validation decisions.
  - TradeLifecycleEngine is emit-only: it wraps scanner._simulate (trail_mult=0.5), forward_walk(intrabar_fixed) and six frozen joint states; mismatch between them is state membership, not an error; it does not invent exit semantics.
  - opportunity outcome/rr fields are a DETECTION stream, not realized truth; realized truth is derived via the governing exit (F-022).
  [research.evidence.asymmetry_contract] (authority: src/research/evidence/asymmetry_contract.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - MC-ASYM-XAUUSD-M15-V1 — same-timestamp ΔMFE holdout.
  - Object frozen in docs/research/asymmetry_object.md. Do not retune PRIMARY after seeing y.
  [research.evidence.run_close_out] (authority: src/research/evidence/run_close_out.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - run_close_out.py — the shared close-out every sealed-contract experiment runs.
  - Named `run_close_out`, NOT `provenance`: `research/provenance.py` already exists and stamps a different thing (truth-standard / cost-model / production-config versions onto an edge_report). Two `provenance` modules one package apart is the name-collision class this repo has been bitten by before (F-063), so the ambiguity is avoided rather than documented.
  - Replaces the identical placeholder tail that all four `research/evidence/*` modules carried:
  - (out_dir / "mt00.json").write_text(json.dumps({"status": "UNRUN", ...}))
  - That wrote the file the contract declares as `mt00_report_path` and put `UNRUN` inside it. The artifact existed, was git-tracked, and proved nothing — a declared measurement was indistinguishable from an executed one (F-056 / F-079 / F-083 / F-085 silent-gap class, found 2026-08-26 by the research-provenance audit).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _cell_mean -> verdict [i] -> _sign -> fingerprint [i] -> corpus_fingerprint_prefix -> finalize_run [i] -> contract_path -> run_mt00
- Called from: research.evidence.asymmetry_contract:contrast_trend_bias, research.evidence.asymmetry_contract:measure, research.evidence.asymmetry_contract:run, research.evidence.context_attribution:fingerprint, research.evidence.context_attribution:run
KNOWN (already recorded - do NOT re-report these):
- F-091: Sealed same-timestamp ΔMFE (SEM-027) keeps FM-054 contrast sign on holdout while unconditional long-path bias flips
- F-119: Research corpus identity is now derived from the bytes consumed: one Corpus SSOT (`corpus_store.load` -> `AdmittedCorpus`) owns every identi

CODE (only these functions are under review; STUBS are context only)
### research.evidence.asymmetry_contract:verdict  (src/research/evidence/asymmetry_contract.py:131-138)
  131| def verdict(train_c: dict, hold_c: dict, n_hold: int) -> str:
  132|     if n_hold < 30 or hold_c["plus"]["n"] < 30 or hold_c["minus"]["n"] < 30:
  133|         return "INSUFFICIENT"
  134|     if _sign(train_c["contrast"]) is None or _sign(hold_c["contrast"]) is None:
  135|         return "INSUFFICIENT"
  136|     if _sign(train_c["contrast"]) == _sign(hold_c["contrast"]):
  137|         return "DIAGNOSTIC_PASS"
  138|     return "DIAGNOSTIC_FAIL"

### research.evidence.asymmetry_contract:_sign  (src/research/evidence/asymmetry_contract.py:121-128)
  121| def _sign(x: float | None) -> int | None:
  122|     if x is None:
  123|         return None
  124|     if x > 0:
  125|         return 1
  126|     if x < 0:
  127|         return -1
  128|     return 0

### research.evidence.asymmetry_contract:fingerprint  (src/research/evidence/asymmetry_contract.py:141-155)
  141| def fingerprint(pairs: list[dict], corpus: AdmittedCorpus) -> dict[str, Any]:
  142|     h = hashlib.sha256(corpus_fingerprint_prefix(corpus) + f"{CONTRACT_ID}|".encode())
  143|     for p in pairs:
  144|         h.update(f"{p['instrument']}|{p['decision_ts']}|{p['delta_mfe']:.10f}".encode())
  145|     return {
  146|         "contract_id": CONTRACT_ID,
  147|         "n": len(pairs),
  148|         "sha256": h.hexdigest(),
  149|         "dataset_id": corpus.dataset_id,
  150|         "corpus_sha256": corpus.sha256,
  151|         "population_hash_inputs": [
  152|             "dataset_id", "corpus_sha256", "contract_id",
  153|             "instrument", "decision_ts", "delta_mfe",
  154|         ],
  155|     }

### research.evidence.run_close_out:finalize_run  (src/research/evidence/run_close_out.py:77-142)
   77| def finalize_run(contract_id: str, out_dir: Path, *,
   78|                  extra: Optional[dict[str, Any]] = None,
   79|                  root: Path = _ROOT) -> dict[str, Any]:
   80|     """Write mt00 (measured), mt01 (honestly unrun), and a run manifest. Returns a summary.
   81| 
   82|     Ordered deliberately: the E-MT-00 probes READ the fingerprint / split / metrics artifacts, so
   83|     this must run after the experiment has written them.
   84|     """
   85|     out_dir = Path(out_dir)
   86|     out_dir.mkdir(parents=True, exist_ok=True)
   87| 
   88|     inst = contract_path(contract_id)
   89|     report = run_mt00(inst, root=root)
   90|     write_report(report, out_dir / "mt00.json")
   91| 
   92|     (out_dir / "mt01.json").write_text(
   93|         json.dumps({**MT01_UNRUN, "contract_id": contract_id}, indent=2, sort_keys=True) + "\n",
   94|         encoding="utf-8",
   95|     )
   96| 
   97|     # Every caller-required manifest field is READ FROM THE SEALED CONTRACT, never invented here.
   98|     # That is the point of the manifest: it records the path that actually ran, and the contract is
   99|     # the only artifact entitled to say what that path was.
  100|     doc = json.loads(inst.read_text(encoding="utf-8"))
  101|     population = doc.get("population") or {}
  102|     manifest = build_manifest(
  103|         command=f"python -m research.evidence ({contract_id})",
  104|         argv=list(sys.argv),
  105|         validation_lens=(doc.get("pipeline_identity") or {}).get("engine_gate_mode", "unknown"),
  106|         exit_model=(doc.get("exits") or {}).get("exit_model_id", "unknown"),
  107|         cost_model_bps=(doc.get("costs") or {}).get("cost_model_id", "unknown"),
  108|         label_source=(doc.get("labels") or {}).get("derivation_authority", "unknown"),
  109|         instruments=list(population.get("instruments") or []),
  110|         timeframe=population.get("timeframe", "unknown"),
  111|         data_source=_corpus_from_inclusion_rule(population.get("inclusion_rule", "")),
  112|         intended_work_item_id=doc.get("experiment_id", contract_id),
  113|         network="none",
  114|         dry_run=True,
  115|         contract_id=contract_id,
  116|         out_dir=str(out_dir).replace("\\", "/"),
  117|         mt00=report.verdict,
  118|         mt01_matrix_coverage="UNRUN",
  119|         economic_claims_allowed=seal_verdict(report.verdict, "UNRUN"),
  120|         # Reuse the existing stamp rather than re-deriving it: which spine truth (ACTIVE_VERSION +
  121|         # config hash) and which canonical feature schema were live when this ran. Fail-open by
  122|         # design there, so it never blocks a research run.
  123|         spine_truth=production_config_block(),
  124|         **(extra or {}),
  125|     )
  126|     write_run(out_dir, manifest, {
  127|         "mt00_verdict": report.verdict,
  128|         "mt00_failing_probes": report.failing,
  129|         "mt00_inconclusive_probes": report.inconclusive,
  130|     })
  131| 
  132|     # Consumer half of the anti-H1 contract: read back what was just written, so a producer that
  133|     # silently failed to emit provenance cannot return a result as if it had.
  134|     require_manifest(out_dir)
  135| 
  136|     return {
  137|         "contract_id": contract_id,
  138|         "mt00": report.verdict,
  139|         "mt00_failing_probes": report.failing,
  140|         "mt00_inconclusive_probes": report.inconclusive,
  141|         "economic_claims_allowed": seal_verdict(report.verdict, "UNRUN"),
  142|     }

### research.measurement.mt00:run_mt00  (src/research/measurement/mt00.py:534-546)
  534| def run_mt00(contract_path: Path | str, root: Path = _ROOT) -> Mt00Report:
  535|     """Evaluate E-MT-00 clean-path probes for one sealed instance. Never mutates the contract."""
  536|     path = Path(contract_path).resolve()
  537|     doc = load_contract(path)
  538|     schema = _schema()
  539|     probes = (_probes_e0(doc, schema, path)
  540|               + _probes_e1(doc, path, root)
  541|               + _probes_e2(doc, root))
  542|     return Mt00Report(
  543|         contract_id=str(doc.get("contract_id") or path.stem),
  544|         verdict=_verdict(probes),
  545|         probes=probes,
  546|     )
STUBS (callees outside this flow - signature + first docstring line only)
- research.evidence.queries:_mean  src/research/evidence/queries.py:46  `def _mean(xs: Iterable[float]) -> float | None:`
- research.measurement.mt00:write_report  src/research/measurement/mt00.py:558  `def write_report(report: Mt00Report, out_path: Path | str) -> Path:`
- utils.run_manifest:build_manifest  src/utils/run_manifest.py:74  `def build_manifest(**fields: Any) -> dict[str, Any]:`  - Build a fully-populated manifest. Raises ManifestFieldError if any required field is absent.
- research.evidence.run_close_out:_corpus_from_inclusion_rule  src/research/evidence/run_close_out.py:66  `def _corpus_from_inclusion_rule(rule: str) -> str:`  - Pull the declared corpus path out of the contract's inclusion_rule prose.
- research.measurement.mt00:seal_verdict  src/research/measurement/mt00.py:549  `def seal_verdict(mt00: str, mt01_matrix_coverage: str) -> bool:`  - The charter's E4 seal. Returns whether economic claims are admissible.
- research.provenance:production_config_block  src/research/provenance.py:107  `def production_config_block() -> dict:`  - Which PRODUCTION config + canonical feature schema were live for this research run.
- utils.run_manifest:write_run  src/utils/run_manifest.py:111  `def write_run(run_dir: Path | str, manifest: dict[str, Any],`  - Write run_manifest.json + assertions.json + RUN_SHA256.txt. Returns the written paths.
- utils.validation_contract:require_manifest  src/utils/validation_contract.py:30  `def require_manifest(run_dir: Path | str) -> dict[str, Any]:`  - Return the manifest for run_dir, or raise MissingManifestError. Anti-H1 gate for any code
- research.measurement.mt00:load_contract  src/research/measurement/mt00.py:123  `def load_contract(path: Path | str) -> dict:`
- research.measurement.mt00:_schema  src/research/measurement/mt00.py:131  `def _schema() -> dict:`
- research.measurement.mt00:_probes_e0  src/research/measurement/mt00.py:141  `def _probes_e0(doc: Mapping[str, Any], schema: Mapping[str, Any], path: Path) -> list[Probe]:`
- research.measurement.mt00:_probes_e1  src/research/measurement/mt00.py:220  `def _probes_e1(doc: Mapping[str, Any], path: Path, root: Path) -> list[Probe]:`
TRIVIAL (omitted, <= 4 lines): _cell_mean, corpus_fingerprint_prefix, contract_path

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


============================== PACKET B-0197 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0197 (tier B) - root research.evidence.asymmetry_contract:main
- Intended behaviour (spec):
  [research.evidence.asymmetry_contract] (authority: src/research/evidence/asymmetry_contract.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - MC-ASYM-XAUUSD-M15-V1 — same-timestamp ΔMFE holdout.
  - Object frozen in docs/research/asymmetry_object.md. Do not retune PRIMARY after seeing y.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> run -> contract_corpus -> measure -> pair_rows -> _parse_ts -> split_pairs -> contrast_trend_bias
- Called from: research.evidence.context_attribution:fingerprint, research.evidence.context_attribution:load_snapshot, research.evidence.context_attribution:run, research.evidence.context_attribution:unit_rows, research.evidence.magnitude_prior:run
KNOWN (already recorded - do NOT re-report these):
- F-091: Sealed same-timestamp ΔMFE (SEM-027) keeps FM-054 contrast sign on holdout while unconditional long-path bias flips
- F-119: Research corpus identity is now derived from the bytes consumed: one Corpus SSOT (`corpus_store.load` -> `AdmittedCorpus`) owns every identi

CODE (only these functions are under review; STUBS are context only)
### research.evidence.asymmetry_contract:main  (src/research/evidence/asymmetry_contract.py:228-239)
  228| def main() -> int:
  229|     import argparse
  230|     p = argparse.ArgumentParser(description="MC-ASYM-XAUUSD-M15-V1 single-pass holdout")
  231|     p.add_argument("--out", default=str(OUT_DEFAULT))
  232|     args = p.parse_args()
  233|     report = run(Path(args.out))
  234|     print(
  235|         f"verdict={report['verdict']} holdout_n={report['holdout']['n']} "
  236|         f"train_contrast={report['train']['trend_bias']['contrast']} "
  237|         f"holdout_contrast={report['holdout']['trend_bias']['contrast']}"
  238|     )
  239|     return 0

### research.evidence.asymmetry_contract:run  (src/research/evidence/asymmetry_contract.py:203-225)
  203| def run(out_dir: Path | None = None) -> dict[str, Any]:
  204|     out_dir = out_dir or OUT_DEFAULT
  205|     corpus = contract_corpus()
  206|     cols = _load_cols(SURFACES["clean_labels"], None)
  207|     report = measure(cols)
  208|     report["corpus_provenance"] = corpus.provenance()
  209|     pairs = pair_rows(cols)
  210|     out_dir.mkdir(parents=True, exist_ok=True)
  211|     fp = fingerprint(pairs, corpus)
  212|     (out_dir / "population_fingerprint.json").write_text(
  213|         json.dumps(fp, indent=2), encoding="utf-8"
  214|     )
  215|     (out_dir / "split_manifest.json").write_text(
  216|         json.dumps(report["split"], indent=2), encoding="utf-8"
  217|     )
  218|     (out_dir / "metrics.json").write_text(
  219|         json.dumps(report, indent=2, default=str), encoding="utf-8"
  220|     )
  221|     # mt00/mt01/run_manifest: measured, not asserted. See research/evidence/provenance.py for why
  222|     # the previous hardcoded {"status": "UNRUN"} write was a silent gap rather than an honest one.
  223|     report["provenance"] = finalize_run(CONTRACT_ID, out_dir)
  224|     report["fingerprint_sha256"] = fp["sha256"]
  225|     return report

### research.evidence.asymmetry_contract:measure  (src/research/evidence/asymmetry_contract.py:158-200)
  158| def measure(cols: dict[str, list]) -> dict[str, Any]:
  159|     pairs = pair_rows(cols)
  160|     train, hold, split = split_pairs(pairs)
  161|     tr = contrast_trend_bias(train)
  162|     ho = contrast_trend_bias(hold)
  163|     v = verdict(tr, ho, len(hold))
  164|     return {
  165|         "contract_id": CONTRACT_ID,
  166|         "sem_id": SEM_ID,
  167|         "authority": "RESEARCH_ONLY",
  168|         "economic_claims_allowed": False,
  169|         "verdict": v,
  170|         "n_pairs": len(pairs),
  171|         "train": {
  172|             "n": len(train),
  173|             "e_delta_mfe": _mean([p["delta_mfe"] for p in train]),
  174|             "trend_bias": tr,
  175|         },
  176|         "holdout": {
  177|             "n": len(hold),
  178|             "e_delta_mfe": _mean([p["delta_mfe"] for p in hold]),
  179|             "trend_bias": ho,
  180|         },
  181|         "sign_match": _sign(tr["contrast"]) == _sign(ho["contrast"]),
  182|         "split": split,
  183|         "diagnostic_cells": {
  184|             "session_holdout": {
  185|                 str(s): _cell_mean(hold, "session", s)
  186|                 for s in sorted({r["session"] for r in hold if r["session"] is not None})
  187|             },
  188|             "volatility_holdout": {
  189|                 str(s): _cell_mean(hold, "volatility", s)
  190|                 for s in sorted({r["volatility"] for r in hold if r["volatility"] is not None})
  191|             },
  192|         },
  193|         "not": [
  194|             "trade PnL",
  195|             "G001",
  196|             "full-sample atlas as this holdout",
  197|             "F-086 stride holdout",
  198|             "session/hour PRIMARY",
  199|         ],
  200|     }

### research.evidence.asymmetry_contract:pair_rows  (src/research/evidence/asymmetry_contract.py:49-80)
   49| def pair_rows(cols: dict[str, list]) -> list[dict[str, Any]]:
   50|     """One record per timestamp that has both long and short y_mfe_r."""
   51|     ts = _col(cols, "decision_ts", "timestamp") or []
   52|     side = [str(s or "").lower() for s in (_col(cols, "side", "direction") or [])]
   53|     mfe = _as_float_y(_col(cols, "y_mfe_r", "path_mfe_r") or [])
   54|     tb = _col(cols, "features.trend_bias") or []
   55|     sess = _col(cols, "features.session") or []
   56|     vol = _col(cols, "features.volatility_regime") or []
   57|     inst = _col(cols, "instrument") or []
   58|     by: dict[str, dict[str, int]] = {}
   59|     for i, t in enumerate(ts):
   60|         by.setdefault(str(t), {})[side[i] if i < len(side) else ""] = i
   61|     pairs: list[dict[str, Any]] = []
   62|     for t, d in by.items():
   63|         if "long" not in d or "short" not in d:
   64|             continue
   65|         li, si = d["long"], d["short"]
   66|         if li >= len(mfe) or si >= len(mfe):
   67|             continue
   68|         if mfe[li] is None or mfe[si] is None:
   69|             continue
   70|         pairs.append({
   71|             "decision_ts": t,
   72|             "ts": _parse_ts(t),
   73|             "instrument": str(inst[li] if li < len(inst) else "XAUUSD"),
   74|             "delta_mfe": float(mfe[li]) - float(mfe[si]),
   75|             "trend_bias": tb[li] if li < len(tb) else None,
   76|             "session": sess[li] if li < len(sess) else None,
   77|             "volatility": vol[li] if li < len(vol) else None,
   78|         })
   79|     pairs.sort(key=lambda r: r["ts"])
   80|     return pairs

### research.evidence.asymmetry_contract:split_pairs  (src/research/evidence/asymmetry_contract.py:83-104)
   83| def split_pairs(pairs: list[dict[str, Any]]) -> tuple[list[dict], list[dict], dict]:
   84|     embargo = timedelta(minutes=_BAR_MINUTES * EMBARGO_BARS)
   85|     purge = timedelta(minutes=_BAR_MINUTES * HORIZON_BARS)
   86|     train_last = HOLDOUT_START - max(embargo, purge)
   87|     train = [p for p in pairs if p["ts"] <= train_last]
   88|     hold = [p for p in pairs if p["ts"] >= HOLDOUT_START]
   89|     dropped = [
   90|         p for p in pairs
   91|         if train_last < p["ts"] < HOLDOUT_START
   92|     ]
   93|     manifest = {
   94|         "holdout_start": HOLDOUT_START.isoformat(sep=" "),
   95|         "train_last_allowed": train_last.isoformat(sep=" "),
   96|         "embargo_bars": EMBARGO_BARS,
   97|         "purge_horizon_bars": HORIZON_BARS,
   98|         "n_train": len(train),
   99|         "n_holdout": len(hold),
  100|         "n_embargo_dropped": len(dropped),
  101|         "f086_stride_spent": False,
  102|         "full_sample_atlas_is_not_this_split": True,
  103|     }
  104|     return train, hold, manifest

### research.evidence.asymmetry_contract:contrast_trend_bias  (src/research/evidence/asymmetry_contract.py:112-118)
  112| def contrast_trend_bias(rows: list[dict]) -> dict[str, Any]:
  113|     pos = _cell_mean(rows, "trend_bias", 1.0)
  114|     neg = _cell_mean(rows, "trend_bias", -1.0)
  115|     c = None
  116|     if pos["e_delta_mfe"] is not None and neg["e_delta_mfe"] is not None:
  117|         c = pos["e_delta_mfe"] - neg["e_delta_mfe"]
  118|     return {"plus": pos, "minus": neg, "contrast": c}
STUBS (callees outside this flow - signature + first docstring line only)
- research.evidence.driver:_load_cols  src/research/evidence/driver.py:78  `def _load_cols(surf: Surface, max_rows: int | None) -> dict[str, list]:`
- research.evidence.asymmetry_contract:fingerprint  src/research/evidence/asymmetry_contract.py:141  `def fingerprint(pairs: list[dict], corpus: AdmittedCorpus) -> dict[str, Any]:`
- research.evidence.run_close_out:finalize_run  src/research/evidence/run_close_out.py:77  `def finalize_run(contract_id: str, out_dir: Path, *,`  - Write mt00 (measured), mt01 (honestly unrun), and a run manifest. Returns a summary.
- data_ingestion.corpus_store:load  src/data_ingestion/corpus_store.py:707  `def load(`  - Return THE authoritative corpus for `path` (see the block comment above).
- research.evidence.asymmetry_contract:verdict  src/research/evidence/asymmetry_contract.py:131  `def verdict(train_c: dict, hold_c: dict, n_hold: int) -> str:`
- research.evidence.queries:_mean  src/research/evidence/queries.py:46  `def _mean(xs: Iterable[float]) -> float | None:`
- research.evidence.asymmetry_contract:_sign  src/research/evidence/asymmetry_contract.py:121  `def _sign(x: float | None) -> int | None:`
- research.evidence.asymmetry_contract:_cell_mean  src/research/evidence/asymmetry_contract.py:107  `def _cell_mean(rows: list[dict], key: str, value: Any) -> dict[str, Any]:`
- research.evidence.queries:_col  src/research/evidence/queries.py:64  `def _col(cols: dict[str, list], *names: str) -> list | None:`
- research.evidence.queries:_as_float_y  src/research/evidence/queries.py:78  `def _as_float_y(y: Sequence[Any]) -> list[float | None]:`
TRIVIAL (omitted, <= 4 lines): contract_corpus, _parse_ts

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.provenance[2]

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


============================== PACKET B-0198 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0198 (tier B) - root research.evidence.__main__:main
- Intended behaviour (spec):
  [research.evidence.atlases] (authority: src/research/evidence/atlases.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Three atlases over the bar×direction outcome surface.
  - 1. Opportunity leakage — path excursion that did not become unit TP. 2. State value — E[MFE], E[MAE], E[time], E[TP1], E[TP2] per already-emitted state. 3. Asymmetry — Long MFE − Short MFE at the same timestamp.
  - Not a training set. Path-conditioned counts are not t=0 policies. CRT engine states are a different grain and are not attached here.
  [research.evidence.driver] (authority: src/research/evidence/driver.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Load the four projections and emit an evidence report.
  - JSONL is the system of record. When the parquet sidecar is FRESH we read it for column pruning; otherwise `iter_records` falls back to JSONL.
  [research.evidence.queries] (authority: src/research/evidence/queries.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Named evidence queries over column maps.
  - Input is a dict[str, list] of equal length (already flattened `features.*` keys). Output is EvidenceRecord list. No model. No re-detection. No new market formula.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _value_bundle -> asymmetry_atlas [i] -> _pair_sides -> _ts_series -> answer_question [i] -> route_question -> write_report [i]
- Called from: research.evidence.__main__:main, research.evidence.atlases:state_value_surface, research.evidence.driver:run, research.evidence.queries:run_named
KNOWN (already recorded - do NOT re-report these):
- F-081: The Visual CRT trade object (chart-visible pool -> sweep -> F-074 directional displacement) carries NO directional edge on XAUUSD — both pre
- F-083: A sealed measurement contract declared an OOS split and two control benchmarks and its run executed neither — 1 of 8 declared evidence artif
- F-090: A frozen t=0 mother-range inside-close trade (SEM-026) meets its diagnostic holdout gate on XAUUSD M15 and still grants no economic authorit
- F-095: Sealed Sujan nested veto chain (SEM-031 / MC-SUJAN-XAUUSD-M15-V1) is a powered REJECT on XAUUSD M15 — gross ≈0, net negative; SEM-023 never 

CODE (only these functions are under review; STUBS are context only)
### research.evidence.atlases:_value_bundle  (src/research/evidence/atlases.py:80-118)
   80| def _value_bundle(cols: dict[str, list], idx: list[int]) -> dict[str, Any]:
   81|     def pick(name: str, *alts: str) -> list[float]:
   82|         series = _col(cols, name, *alts)
   83|         if series is None:
   84|             return []
   85|         out: list[float] = []
   86|         for i in idx:
   87|             v = series[i]
   88|             if v is None:
   89|                 continue
   90|             try:
   91|                 x = float(v)
   92|             except (TypeError, ValueError):
   93|                 continue
   94|             if x == x:
   95|                 out.append(x)
   96|         return out
   97| 
   98|     mfe = pick("y_mfe_r", "path_mfe_r")
   99|     mae = pick("y_mae_r_heat", "path_mae_r_heat")
  100|     t_mfe = pick("y_time_to_mfe")
  101|     hold = pick("y_holding_bars")
  102|     tp1 = pick("y_tp1")
  103|     tp2 = pick("y_tp2")
  104|     e_mfe = _mean(mfe)
  105|     e_mae = _mean(mae)
  106|     path_net = None if e_mfe is None or e_mae is None else e_mfe - e_mae
  107|     return {
  108|         "n": len(idx),
  109|         "e_mfe": e_mfe,
  110|         "e_mae": e_mae,
  111|         "e_time_to_mfe": _mean(t_mfe),
  112|         "e_holding_bars": _mean(hold),
  113|         "e_tp1": _mean(tp1),
  114|         "e_tp2": _mean(tp2),
  115|         "path_net": path_net,
  116|         "mfe_p50": _pct(mfe, 50),
  117|         "mae_p50": _pct(mae, 50),
  118|     }

### research.evidence.atlases:asymmetry_atlas  (src/research/evidence/atlases.py:322-429)
  322| def asymmetry_atlas(cols: dict[str, list]) -> list[EvidenceRecord]:
  323|     pairs = _pair_sides(cols)
  324|     mfe = _as_float_y(_col(cols, "y_mfe_r", "path_mfe_r") or [])
  325|     mae = _as_float_y(_col(cols, "y_mae_r_heat", "path_mae_r_heat") or [])
  326|     tp1 = _as_float_y(_y_tp1(cols)) if _col(cols, "y_tp1") is not None else []
  327|     n_pairs = len(pairs)
  328|     if n_pairs < 30:
  329|         return [EvidenceRecord(
  330|             question="asymmetry atlas",
  331|             surface="clean_labels",
  332|             n=n_pairs,
  333|             effect_name="paired_timestamps",
  334|             effect_size=None,
  335|             confidence="INSUFFICIENT",
  336|             candidate_finding=f"Need paired long+short at the same timestamp; got {n_pairs}.",
  337|         )]
  338| 
  339|     def _delta(series: list, li: int, si: int) -> float | None:
  340|         if li >= len(series) or si >= len(series):
  341|             return None
  342|         a, b = series[li], series[si]
  343|         if a is None or b is None:
  344|             return None
  345|         return float(a) - float(b)
  346| 
  347|     d_mfe = [d for li, si, _ in pairs if (d := _delta(mfe, li, si)) is not None]
  348|     d_mae = [d for li, si, _ in pairs if (d := _delta(mae, li, si)) is not None]
  349|     d_tp1 = [d for li, si, _ in pairs if (d := _delta(tp1, li, si)) is not None]
  350|     e_dmfe = _mean(d_mfe)
  351|     pos = sum(1 for x in d_mfe if x > 0) / len(d_mfe) if d_mfe else None
  352|     recs = [
  353|         EvidenceRecord(
  354|             question="asymmetry: Long MFE − Short MFE (unconditional)",
  355|             surface="clean_labels",
  356|             n=len(d_mfe),
  357|             effect_name="e_long_mfe_minus_short_mfe",
  358|             effect_size=e_dmfe,
  359|             confidence=descriptive_confidence(len(d_mfe)),
  360|             candidate_finding=(
  361|                 f"Paired timestamps n={n_pairs}. E[MFE_L−MFE_S]={e_dmfe}; "
  362|                 f"P(ΔMFE>0)={pos}; median={_pct(d_mfe, 50)}. "
  363|                 "Same-bar both-sides grain. Directional path information, not a trade."
  364|             ),
  365|             extra={
  366|                 "n_pairs": n_pairs,
  367|                 "p_delta_mfe_gt_0": pos,
  368|                 "median": _pct(d_mfe, 50),
  369|                 "p10": _pct(d_mfe, 10),
  370|                 "p90": _pct(d_mfe, 90),
  371|                 "e_delta_mae": _mean(d_mae),
  372|                 "e_delta_tp1": _mean(d_tp1),
  373|             },
  374|         )
  375|     ]
  376|     # Condition on t=0 discrete state (shared across sides — read the long row).
  377|     for col, label in _STATE_COLS:
  378|         if label == "side":
  379|             continue
  380|         if col not in cols:
  381|             continue
  382|         buckets: dict[str, list[float]] = defaultdict(list)
  383|         for li, si, _t in pairs:
  384|             d = _delta(mfe, li, si)
  385|             if d is None:
  386|                 continue
  387|             buckets[_flag_level(label, cols[col][li])].append(d)
  388|         cells = []
  389|         means = []
  390|         for level, vs in sorted(buckets.items(), key=lambda kv: -len(kv[1])):
  391|             if len(vs) < 30:
  392|                 continue
  393|             mu = _mean(vs)
  394|             cells.append({
  395|                 "state": f"{label}={level}",
  396|                 "n": len(vs),
  397|                 "e_delta_mfe": mu,
  398|                 "excess_vs_uncond": None if mu is None or e_dmfe is None else mu - e_dmfe,
  399|                 "p_delta_gt_0": sum(1 for x in vs if x > 0) / len(vs),
  400|             })
  401|             if mu is not None:
  402|                 means.append(mu)
  403|         spread = (max(means) - min(means)) if len(means) >= 2 else 0.0
  404|         recs.append(EvidenceRecord(
  405|             question=f"asymmetry given {label}",
  406|             surface="clean_labels",
  407|             n=n_pairs,
  408|             effect_name="delta_mfe_spread_across_cells",
  409|             effect_size=spread,
  410|             confidence=contrast_confidence(n_pairs, abs(spread), floor=0.05),
  411|             candidate_finding=(
  412|                 f"{label}: E[MFE_L−MFE_S] spread={spread:.4f} across {len(cells)} cells. "
  413|                 "Excess vs unconditional is the directional association."
  414|             ),
  415|             extra={"cells": cells, "unconditional_e_delta_mfe": e_dmfe},
  416|         ))
  417|     recs.append(EvidenceRecord(
  418|         question="asymmetry atlas scope",
  419|         surface="clean_labels",
  420|         n=n_pairs,
  421|         effect_name="paired_grain",
  422|         effect_size=float(n_pairs),
  423|         confidence="CERTAIN",
  424|         candidate_finding=(
  425|             "Asymmetry uses the bar×direction grain the ledger actually has. "
  426|             "It does not use CRT TRADE_OPENED. Information ≠ value ≠ authority."
  427|         ),
  428|     ))
  429|     return recs

### research.evidence.atlases:_pair_sides  (src/research/evidence/atlases.py:308-319)
  308| def _pair_sides(cols: dict[str, list]) -> list[tuple[int, int, str]]:
  309|     ts = _ts_series(cols)
  310|     side = [str(s or "").lower() for s in _side_series(cols)]
  311|     by: dict[str, dict[str, int]] = {}
  312|     for i, t in enumerate(ts):
  313|         key = str(t)
  314|         by.setdefault(key, {})[side[i] if i < len(side) else ""] = i
  315|     pairs: list[tuple[int, int, str]] = []
  316|     for t, d in by.items():
  317|         if "long" in d and "short" in d:
  318|             pairs.append((d["long"], d["short"], t))
  319|     return pairs

### research.evidence.queries:answer_question  (src/research/evidence/queries.py:781-800)
  781| def answer_question(
  782|     question: str,
  783|     *,
  784|     lab: dict[str, list] | None = None,
  785|     tel: dict[str, list] | None = None,
  786|     ev: dict[str, list] | None = None,
  787| ) -> list[EvidenceRecord]:
  788|     dest = route_question(question)
  789|     recs = run_named(dest, lab=lab, tel=tel, ev=ev)
  790|     recs.insert(0, EvidenceRecord(
  791|         question=question,
  792|         surface="catalog",
  793|         n=len(recs),
  794|         effect_name="route",
  795|         effect_size=None,
  796|         confidence="CERTAIN",
  797|         candidate_finding=f"Routed {question!r} → {dest} ({len(recs)} evidence records).",
  798|         extra={"route": dest},
  799|     ))
  800|     return recs

### research.evidence.queries:route_question  (src/research/evidence/queries.py:712-717)
  712| def route_question(question: str) -> str:
  713|     q = question.lower()
  714|     for keys, dest in _ROUTES:
  715|         if any(k in q for k in keys):
  716|             return dest
  717|     return "all"

### research.evidence.driver:write_report  (src/research/evidence/driver.py:173-203)
  173| def write_report(report: dict[str, Any], out_dir: Path) -> Path:
  174|     out_dir.mkdir(parents=True, exist_ok=True)
  175|     path = out_dir / "report.json"
  176|     path.write_text(json.dumps(report, indent=2, default=str), encoding="utf-8")
  177|     # compact candidate-finding index
  178|     idx = [
  179|         {
  180|             "question": r["question"],
  181|             "n": r["n"],
  182|             "effect_name": r["effect_name"],
  183|             "effect_size": r["effect_size"],
  184|             "confidence": r["confidence"],
  185|             "candidate_finding": r["candidate_finding"],
  186|         }
  187|         for r in report["records"]
  188|         if r.get("effect_name") not in {"features_enumerated", "no_redetection",
  189|                                         "coincidence_not_certification", "not_joined_to_94k"}
  190|         or "quality" in r.get("question", "")
  191|     ]
  192|     (out_dir / "candidate_findings.json").write_text(
  193|         json.dumps(idx, indent=2, default=str), encoding="utf-8"
  194|     )
  195|     atlas = {
  196|         "leakage": [r for r in report["records"] if "leak" in r.get("question", "")],
  197|         "state_value": [r for r in report["records"] if r.get("question", "").startswith("state value")],
  198|         "asymmetry": [r for r in report["records"] if "asymmetry" in r.get("question", "")],
  199|     }
  200|     (out_dir / "atlases.json").write_text(
  201|         json.dumps(atlas, indent=2, default=str), encoding="utf-8"
  202|     )
  203|     return path
STUBS (callees outside this flow - signature + first docstring line only)
- research.evidence.queries:_col  src/research/evidence/queries.py:64  `def _col(cols: dict[str, list], *names: str) -> list | None:`
- research.evidence.queries:_mean  src/research/evidence/queries.py:46  `def _mean(xs: Iterable[float]) -> float | None:`
- research.evidence.queries:_pct  src/research/evidence/queries.py:51  `def _pct(xs: Sequence[float], p: float) -> float | None:`
- research.evidence.queries:_as_float_y  src/research/evidence/queries.py:78  `def _as_float_y(y: Sequence[Any]) -> list[float | None]:`
- research.evidence.queries:_y_tp1  src/research/evidence/queries.py:71  `def _y_tp1(cols: dict[str, list]) -> list:`
- research.evidence.records:descriptive_confidence  src/research/evidence/records.py:47  `def descriptive_confidence(n: int) -> str:`  - Counts of what the file contains. Not an economic claim.
- research.evidence.atlases:_flag_level  src/research/evidence/atlases.py:67  `def _flag_level(label: str, raw: Any) -> str:`  - Collapse 0/1 ontology flags; leave session/hour/vol/trend_bias as emitted.
- research.evidence.records:contrast_confidence  src/research/evidence/records.py:54  `def contrast_confidence(n: int, abs_delta: float, floor: float = 0.02) -> str:`  - Rate/mean contrast. Never CERTAIN — that band is reserved for file counts.
- research.evidence.atlases:_side_series  src/research/evidence/atlases.py:59  `def _side_series(cols: dict[str, list]) -> list:`
- research.evidence.queries:run_named  src/research/evidence/queries.py:720  `def run_named(`
TRIVIAL (omitted, <= 4 lines): _ts_series

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
_delta, research.evidence.records.EvidenceRecord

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


============================== PACKET B-0199 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0199 (tier B) - root research.evidence.context_attribution:_agree_parent_crt
- Intended behaviour (spec):
  [research.evidence.context_attribution] (authority: src/research/evidence/context_attribution.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - MC-CTXATTR-XAUUSD-M15-V1 — does any context family add value beyond CRT state alone?
  - CH-v3-unified-market-structure-v1. SEM-036. Object frozen in `docs/research/context_attribution_object.md`. Contract sealed and floor-green BEFORE this module existed (the F-083 lesson).
  - THE QUESTION, AND WHY IT IS ASKED THIS WAY ------------------------------------------ "Which context features improve expectancy beyond CRT alone?" cannot be asked of CRT's own trade ledger: that ledger holds **3 trades** across 47,275 XAUUSD M15 bars. Eleven families against n=3 is not an underpowered study, it is not a study.
  - So the population is inverted, exactly as F-086 did: every bar, both directions, labelled at source by `multi_tp_walk` under the production two-target geometry (SEM-017) — 94,314 units on the PRIMARY arm. The CRT state is not discarded, it becomes the STRATUM.
  - "BEYOND CRT ALONE" IS A CONSTRUCTION, NOT A CAVEAT -------------------------------------------------- The primary metric is `delta_within_stratum`: the mean-preserving size overlay (`rnet_overlay.overlay`'s formula, k=0.5 frozen) computed INSIDE each `crt_state_after` stratum, then aggregated stratum-size-weighted. Because the weights average to 1 within every stratum, a family cannot score by proxying for CRT state — the CRT contribution is differenced out by construction rather than argued away in prose.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _agree_parent_crt -> _agree_htf [i] -> _match -> _agree_objective [i] -> _zone_agree [i] -> _agree_choch [i] -> _agree_eqh_eql [i] -> _agree_pdh_pdl [i]
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-097: No declared context family adds expectancy beyond CRT state alone on XAUUSD M15 — a POWERED 0-of-22 null, and the apparent effects are CRT s

CODE (only these functions are under review; STUBS are context only)
### research.evidence.context_attribution:_agree_htf  (src/research/evidence/context_attribution.py:112-119)
  112| def _agree_htf(s: dict, side: str) -> Optional[bool]:
  113|     st = s.get("htf_state")
  114|     if not st or st == "UNKNOWN":
  115|         return None
  116|     bias = s.get("parent_bias")
  117|     if not bias or bias == "NONE":
  118|         return None
  119|     return st == "EXPANSION" and _match(bias, side)

### research.evidence.context_attribution:_zone_agree  (src/research/evidence/context_attribution.py:129-134)
  129| def _zone_agree(family: str) -> Callable[[dict, str], Optional[bool]]:
  130|     def f(s: dict, side: str) -> Optional[bool]:
  131|         if not s.get(f"{family}_present"):
  132|             return None  # absence is not disagreement — it is no reading
  133|         return bool(s.get(f"{family}_bullish")) == (side == "long")
  134|     return f

### research.evidence.context_attribution:_agree_choch  (src/research/evidence/context_attribution.py:137-143)
  137| def _agree_choch(s: dict, side: str) -> Optional[bool]:
  138|     if s.get("choch_basis") != "PIPELINE_FM057_FM054":
  139|         return None
  140|     v = s.get("choch_value")
  141|     if v is None or v == 0:
  142|         return None
  143|     return (v > 0) == (side == "long")

### research.evidence.context_attribution:_agree_eqh_eql  (src/research/evidence/context_attribution.py:146-152)
  146| def _agree_eqh_eql(s: dict, side: str) -> Optional[bool]:
  147|     """Resting liquidity on the far side of the trade: a long wants equal-lows below (a pool to
  148|     push off), a short wants equal-highs above."""
  149|     hi, lo = bool(s.get("eqh_present")), bool(s.get("eql_present"))
  150|     if hi == lo:
  151|         return None  # both or neither: no asymmetric reading
  152|     return lo if side == "long" else hi

### research.evidence.context_attribution:_agree_pdh_pdl  (src/research/evidence/context_attribution.py:155-162)
  155| def _agree_pdh_pdl(s: dict, side: str) -> Optional[bool]:
  156|     if not (s.get("pdh_present") and s.get("pdl_present")):
  157|         return None
  158|     dh, dl = s.get("pdh_distance"), s.get("pdl_distance")
  159|     if dh is None or dl is None:
  160|         return None
  161|     nearer_low = abs(dl) < abs(dh)
  162|     return nearer_low if side == "long" else (not nearer_low)
TRIVIAL (omitted, <= 4 lines): _agree_parent_crt, _match, _agree_objective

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


============================== PACKET B-0200 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0200 (tier B) - root research.evidence.context_attribution:_agree_composite
- Intended behaviour (spec):
  [research.evidence.context_attribution] (authority: src/research/evidence/context_attribution.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - MC-CTXATTR-XAUUSD-M15-V1 — does any context family add value beyond CRT state alone?
  - CH-v3-unified-market-structure-v1. SEM-036. Object frozen in `docs/research/context_attribution_object.md`. Contract sealed and floor-green BEFORE this module existed (the F-083 lesson).
  - THE QUESTION, AND WHY IT IS ASKED THIS WAY ------------------------------------------ "Which context features improve expectancy beyond CRT alone?" cannot be asked of CRT's own trade ledger: that ledger holds **3 trades** across 47,275 XAUUSD M15 bars. Eleven families against n=3 is not an underpowered study, it is not a study.
  - So the population is inverted, exactly as F-086 did: every bar, both directions, labelled at source by `multi_tp_walk` under the production two-target geometry (SEM-017) — 94,314 units on the PRIMARY arm. The CRT state is not discarded, it becomes the STRATUM.
  - "BEYOND CRT ALONE" IS A CONSTRUCTION, NOT A CAVEAT -------------------------------------------------- The primary metric is `delta_within_stratum`: the mean-preserving size overlay (`rnet_overlay.overlay`'s formula, k=0.5 frozen) computed INSIDE each `crt_state_after` stratum, then aggregated stratum-size-weighted. Because the weights average to 1 within every stratum, a family cannot score by proxying for CRT state — the CRT contribution is differenced out by construction rather than argued away in prose.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _agree_composite -> fingerprint [i]
- Called from: research.evidence.context_attribution:run
KNOWN (already recorded - do NOT re-report these):
- F-097: No declared context family adds expectancy beyond CRT state alone on XAUUSD M15 — a POWERED 0-of-22 null, and the apparent effects are CRT s

CODE (only these functions are under review; STUBS are context only)
### research.evidence.context_attribution:_agree_composite  (src/research/evidence/context_attribution.py:179-193)
  179| def _agree_composite(s: dict, side: str) -> Optional[bool]:
  180|     """Majority of the ten single-family readings. Ties and all-abstain are excluded.
  181| 
  182|     NOT independent of its parts — it is a function of them. It is counted inside the 22
  183|     pre-registered tests and inside the pass-count ceiling rather than presented as separate
  184|     evidence, which is what the contract's `open_risks_non_blocking` records.
  185|     """
  186|     votes = [f(s, side) for f in SINGLE_FAMILIES.values()]
  187|     seen = [v for v in votes if v is not None]
  188|     if not seen:
  189|         return None
  190|     agree = sum(1 for v in seen if v)
  191|     if agree * 2 == len(seen):
  192|         return None
  193|     return agree * 2 > len(seen)

### research.evidence.context_attribution:fingerprint  (src/research/evidence/context_attribution.py:604-623)
  604| def fingerprint(rows: list, corpus=None) -> dict:
  605|     corpus = corpus or contract_corpus()
  606|     h = hashlib.sha256(corpus_fingerprint_prefix(corpus) + f"{CONTRACT_ID}|".encode())
  607|     for r in rows:
  608|         h.update(f"{r['bar_index']}|{r['decision_ts']}|{r['side']}|{r['stratum']}|"
  609|                  f"{r['y_R_net']:.10f}".encode())
  610|     return {
  611|         "contract_id": CONTRACT_ID,
  612|         "n": len(rows),
  613|         "sha256": h.hexdigest(),
  614|         "dataset_id": corpus.dataset_id,
  615|         "corpus_path": Path(corpus.path).as_posix(),
  616|         "corpus_sha256": corpus.sha256,
  617|         "primary_arm": {"sl_geom": PRIMARY_SL_GEOM, "tie_break": PRIMARY_TIE_BREAK},
  618|         "population_hash_inputs": [
  619|             "instrument", "timestamp", "direction", "bar_index", "crt_state_after",
  620|             "sl_geom", "tie_break", "dataset_id", "corpus_sha256",
  621|             "snapshot_schema_version", "contract_id",
  622|         ],
  623|     }
STUBS (callees outside this flow - signature + first docstring line only)
- research.evidence.asymmetry_contract:contract_corpus  src/research/evidence/asymmetry_contract.py:28  `def contract_corpus() -> AdmittedCorpus:`  - The contract's corpus, from the SSOT (CH-corpus-ssot 2026-10-08). Replaces the former
- research.evidence.asymmetry_contract:corpus_fingerprint_prefix  src/research/evidence/asymmetry_contract.py:35  `def corpus_fingerprint_prefix(corpus: AdmittedCorpus) -> bytes:`  - The corpus identity every population fingerprint hashes FIRST, so the declared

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


============================== PACKET B-0201 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0201 (tier B) - root research.evidence.context_attribution:main
- Intended behaviour (spec):
  [research.evidence.context_attribution] (authority: src/research/evidence/context_attribution.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - MC-CTXATTR-XAUUSD-M15-V1 — does any context family add value beyond CRT state alone?
  - CH-v3-unified-market-structure-v1. SEM-036. Object frozen in `docs/research/context_attribution_object.md`. Contract sealed and floor-green BEFORE this module existed (the F-083 lesson).
  - THE QUESTION, AND WHY IT IS ASKED THIS WAY ------------------------------------------ "Which context features improve expectancy beyond CRT alone?" cannot be asked of CRT's own trade ledger: that ledger holds **3 trades** across 47,275 XAUUSD M15 bars. Eleven families against n=3 is not an underpowered study, it is not a study.
  - So the population is inverted, exactly as F-086 did: every bar, both directions, labelled at source by `multi_tp_walk` under the production two-target geometry (SEM-017) — 94,314 units on the PRIMARY arm. The CRT state is not discarded, it becomes the STRATUM.
  - "BEYOND CRT ALONE" IS A CONSTRUCTION, NOT A CAVEAT -------------------------------------------------- The primary metric is `delta_within_stratum`: the mean-preserving size overlay (`rnet_overlay.overlay`'s formula, k=0.5 frozen) computed INSIDE each `crt_state_after` stratum, then aggregated stratum-size-weighted. Because the weights average to 1 within every stratum, a family cannot score by proxying for CRT state — the CRT contribution is differenced out by construction rather than argued away in prose.
  [research.evidence.magnitude_prior] (authority: src/research/evidence/magnitude_prior.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - MC-MAGPRIOR-XAUUSD-M15-V1 — trend_bias as magnitude/time prior on a given side.
  - Object frozen in docs/research/magnitude_prior_object.md. Do not retune PRIMARY after seeing y. Not SEM-027. Not a side picker.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): delta_within_stratum -> _overlay_cells -> _delta -> delta_marginal [i] -> block_permutation_p [i] -> shuffled_context_control [i] -> _sign [i] -> benjamini_hochberg [i]
- Called from: research.evidence.context_attribution:measure, research.evidence.magnitude_prior:measure, research.evidence.magnitude_prior:verdict, research.evidence.mother_range_prior:measure, research.evidence.mother_range_prior:verdict
KNOWN (already recorded - do NOT re-report these):
- F-092: Sealed magnitude/time prior (SEM-028) keeps agree-side MFE lift and faster time-to-MFE on holdout
- F-097: No declared context family adds expectancy beyond CRT state alone on XAUUSD M15 — a POWERED 0-of-22 null, and the apparent effects are CRT s

CODE (only these functions are under review; STUBS are context only)
### research.evidence.context_attribution:delta_within_stratum  (src/research/evidence/context_attribution.py:348-409)
  348| def delta_within_stratum(rows: list, predicate, side: str, y_key: str) -> dict:
  349|     """PRIMARY. Overlay computed inside each CRT stratum on STRATUM-CENTERED y, then
  350|     aggregated stratum-size-weighted.
  351| 
  352|     TWO corrections are needed for this to actually mean "beyond CRT alone", and both were
  353|     found by `test_delta_within_stratum_is_zero_when_context_is_pure_crt_proxy` BEFORE any
  354|     outcome was computed:
  355| 
  356|     1. **Centering.** The raw overlay delta is `k * (n_a*mean_a - n_d*mean_d) / n`. If the
  357|        context carries NO information (`mean_a == mean_d == m`) that reduces to
  358|        `k * m * (n_a - n_d) / n` — non-zero whenever the cells are unbalanced and the stratum
  359|        mean is non-zero. On this population the base rate is about -0.29R, so an
  360|        information-free context with a lopsided agree/disagree split would score a spurious
  361|        effect. Centering y on its own stratum mean first removes exactly that term: the
  362|        centered cells satisfy `n_a*mean_a + n_d*mean_d == 0`, so the delta is zero iff the
  363|        agree cell mean equals the stratum mean, which is the definition of "no within-stratum
  364|        information".
  365| 
  366|     2. **Single-cell strata contribute nothing.** If every row in a stratum agrees (or every
  367|        row disagrees) the overlay is not a contrast at all, it is a uniform rescale by `1+k`.
  368|        Such a stratum carries no within-stratum evidence and is skipped rather than folded in
  369|        as a large apparent effect.
  370| 
  371|     With both, a family cannot score by proxying for the stratum variable — verified
  372|     numerically on a planted confound, not asserted in prose.
  373|     """
  374|     by_stratum: dict = defaultdict(list)
  375|     for r in rows:
  376|         if r["side"] == side:
  377|             by_stratum[r["stratum"]].append(r)
  378| 
  379|     total_n = 0
  380|     weighted = 0.0
  381|     n_agree = n_dis = 0
  382|     occupancy: dict = {}
  383|     for stratum, srows in by_stratum.items():
  384|         a, d = _overlay_cells(srows, predicate, side, y_key)
  385|         n = len(a) + len(d)
  386|         informative = bool(a) and bool(d)
  387|         occupancy[stratum] = {
  388|             "n_units": len(srows), "n_scored": n,
  389|             "n_agree": len(a), "n_disagree": len(d),
  390|             "informative": informative,
  391|         }
  392|         if not informative:
  393|             continue
  394|         m = (sum(a) + sum(d)) / n
  395|         dl = _delta([x - m for x in a], [x - m for x in d])
  396|         if dl is None:
  397|             continue
  398|         weighted += dl * n
  399|         total_n += n
  400|         n_agree += len(a)
  401|         n_dis += len(d)
  402|     return {
  403|         "delta": (weighted / total_n) if total_n else None,
  404|         "n_scored": total_n,
  405|         "n_agree": n_agree,
  406|         "n_disagree": n_dis,
  407|         "n_strata": len([s for s, o in occupancy.items() if o["informative"]]),
  408|         "stratum_occupancy": occupancy,
  409|     }

### research.evidence.context_attribution:_overlay_cells  (src/research/evidence/context_attribution.py:320-331)
  320| def _overlay_cells(rows: list, predicate, side: str, y_key: str) -> tuple:
  321|     """(agree_ys, disagree_ys) for one family x direction."""
  322|     agree_ys: list = []
  323|     dis_ys: list = []
  324|     for r in rows:
  325|         if r["side"] != side:
  326|             continue
  327|         verdict = predicate(r["snap"], side)
  328|         if verdict is None:
  329|             continue
  330|         (agree_ys if verdict else dis_ys).append(r[y_key])
  331|     return agree_ys, dis_ys

### research.evidence.context_attribution:_delta  (src/research/evidence/context_attribution.py:334-345)
  334| def _delta(agree_ys: list, dis_ys: list, k: float = K) -> Optional[float]:
  335|     """Mean-preserving overlay delta: E[w*y] - E[y], w = 1+k on agree, 1-k on disagree.
  336| 
  337|     Identical formula to `rnet_overlay.overlay` — reused rather than reinvented so the two
  338|     programs' numbers mean the same thing.
  339|     """
  340|     ys = agree_ys + dis_ys
  341|     if not ys:
  342|         return None
  343|     e_y = sum(ys) / len(ys)
  344|     e_wy = (sum((1.0 + k) * x for x in agree_ys) + sum((1.0 - k) * x for x in dis_ys)) / len(ys)
  345|     return e_wy - e_y

### research.evidence.context_attribution:delta_marginal  (src/research/evidence/context_attribution.py:412-419)
  412| def delta_marginal(rows: list, predicate, side: str, y_key: str) -> dict:
  413|     """DIAGNOSTIC. The same overlay ignoring strata.
  414| 
  415|     `delta_marginal - delta_within_stratum` is the CRT-proxy component: the part of a naive
  416|     result that was really the CRT state wearing this family's name.
  417|     """
  418|     a, d = _overlay_cells(rows, predicate, side, y_key)
  419|     return {"delta": _delta(a, d), "n_agree": len(a), "n_disagree": len(d)}

### research.evidence.context_attribution:block_permutation_p  (src/research/evidence/context_attribution.py:426-457)
  426| def block_permutation_p(rows: list, predicate, side: str, y_key: str,
  427|                         observed: Optional[float], *, seed: int) -> Optional[float]:
  428|     """Two-sided p from a BLOCK permutation null (block = 40 bars, 199 permutations).
  429| 
  430|     Block, not iid: F-086 MEASURED the label autocorrelation (+0.292 at lag 1, +0.003 by lag
  431|     20), so an iid shuffle would understate the null's spread and manufacture significance.
  432|     Blocks of `y` are rotated against the (unchanged) context, which destroys the
  433|     context->outcome association while preserving both marginals and the autocorrelation.
  434|     """
  435|     if observed is None:
  436|         return None
  437|     side_rows = [r for r in rows if r["side"] == side]
  438|     if len(side_rows) < PERM_BLOCK_BARS * 2:
  439|         return None
  440|     ys = [r[y_key] for r in side_rows]
  441|     n = len(ys)
  442|     n_blocks = max(1, n // PERM_BLOCK_BARS)
  443|     rng = random.Random(seed)
  444| 
  445|     hits = 0
  446|     for _ in range(PERM_N):
  447|         blocks = [ys[i * PERM_BLOCK_BARS:(i + 1) * PERM_BLOCK_BARS] for i in range(n_blocks)]
  448|         tail = ys[n_blocks * PERM_BLOCK_BARS:]
  449|         rng.shuffle(blocks)
  450|         shuffled = [y for b in blocks for y in b] + tail
  451|         permuted = [dict(r, **{y_key: shuffled[i]}) for i, r in enumerate(side_rows)]
  452|         d = delta_within_stratum(permuted, predicate, side, y_key)["delta"]
  453|         if d is not None and abs(d) >= abs(observed):
  454|             hits += 1
  455|     # +1 / +1 so p is never exactly 0: with 199 permutations the attainable floor is 0.005, and
  456|     # reporting 0.0 would claim more resolution than the design has.
  457|     return (hits + 1) / (PERM_N + 1)

### research.evidence.context_attribution:shuffled_context_control  (src/research/evidence/context_attribution.py:460-473)
  460| def shuffled_context_control(rows: list, predicate, side: str, y_key: str, *, seed: int) -> Optional[float]:
  461|     """Permute the context WITHIN each stratum. The exact null for `delta_within_stratum`:
  462|     it destroys the context->outcome link while preserving CRT state and both marginals."""
  463|     by_stratum: dict = defaultdict(list)
  464|     for r in rows:
  465|         if r["side"] == side:
  466|             by_stratum[r["stratum"]].append(r)
  467|     rng = random.Random(seed)
  468|     rebuilt: list = []
  469|     for srows in by_stratum.values():
  470|         snaps = [r["snap"] for r in srows]
  471|         rng.shuffle(snaps)
  472|         rebuilt.extend(dict(r, snap=snaps[i]) for i, r in enumerate(srows))
  473|     return delta_within_stratum(rebuilt, predicate, side, y_key)["delta"]

### research.evidence.magnitude_prior:_sign  (src/research/evidence/magnitude_prior.py:168-175)
  168| def _sign(x: float | None) -> int | None:
  169|     if x is None:
  170|         return None
  171|     if x > 0:
  172|         return 1
  173|     if x < 0:
  174|         return -1
  175|     return 0

### research.evidence.context_attribution:benjamini_hochberg  (src/research/evidence/context_attribution.py:487-502)
  487| def benjamini_hochberg(pvals: dict, q: float = BH_Q) -> dict:
  488|     """BH-FDR survival flags over the pre-registered family of tests.
  489| 
  490|     BH rather than Bonferroni: at an effective independent n near 941 per direction, Bonferroni
  491|     over 22 has essentially no power and would guarantee a vacuous null whatever is there.
  492|     """
  493|     items = sorted(((k, p) for k, p in pvals.items() if p is not None), key=lambda kv: kv[1])
  494|     m = len(items)
  495|     survive = {k: False for k in pvals}
  496|     largest = -1
  497|     for i, (_, p) in enumerate(items, start=1):
  498|         if p <= (i / m) * q:
  499|             largest = i
  500|     for i, (k, _) in enumerate(items, start=1):
  501|         survive[k] = i <= largest
  502|     return survive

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

