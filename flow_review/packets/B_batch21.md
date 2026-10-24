
============================== PACKET B-0202 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0202 (tier B) - root research.evidence.context_attribution:main
- Intended behaviour (spec):
  [research.evidence.context_attribution] (authority: src/research/evidence/context_attribution.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - MC-CTXATTR-XAUUSD-M15-V1 — does any context family add value beyond CRT state alone?
  - CH-v3-unified-market-structure-v1. SEM-036. Object frozen in `docs/research/context_attribution_object.md`. Contract sealed and floor-green BEFORE this module existed (the F-083 lesson).
  - THE QUESTION, AND WHY IT IS ASKED THIS WAY ------------------------------------------ "Which context features improve expectancy beyond CRT alone?" cannot be asked of CRT's own trade ledger: that ledger holds **3 trades** across 47,275 XAUUSD M15 bars. Eleven families against n=3 is not an underpowered study, it is not a study.
  - So the population is inverted, exactly as F-086 did: every bar, both directions, labelled at source by `multi_tp_walk` under the production two-target geometry (SEM-017) — 94,314 units on the PRIMARY arm. The CRT state is not discarded, it becomes the STRATUM.
  - "BEYOND CRT ALONE" IS A CONSTRUCTION, NOT A CAVEAT -------------------------------------------------- The primary metric is `delta_within_stratum`: the mean-preserving size overlay (`rnet_overlay.overlay`'s formula, k=0.5 frozen) computed INSIDE each `crt_state_after` stratum, then aggregated stratum-size-weighted. Because the weights average to 1 within every stratum, a family cannot score by proxying for CRT state — the CRT contribution is differenced out by construction rather than argued away in prose.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> run -> load_snapshot -> unit_rows -> measure -> split_rows -> long_only_control -> _mean
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-097: No declared context family adds expectancy beyond CRT state alone on XAUUSD M15 — a POWERED 0-of-22 null, and the apparent effects are CRT s

CODE (only these functions are under review; STUBS are context only)
### research.evidence.context_attribution:main  (src/research/evidence/context_attribution.py:657-674)
  657| def main(argv=None) -> int:
  658|     import argparse
  659| 
  660|     p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
  661|     p.add_argument("--out", default=str(OUT_DEFAULT))
  662|     p.add_argument("--labels", default=str(LABELS_DEFAULT))
  663|     p.add_argument("--snapshot", default=str(SNAPSHOT_DEFAULT))
  664|     p.add_argument("--y", default="y_R_net", choices=["y_R_net", "y_R_gross"])
  665|     args = p.parse_args(argv)
  666|     rep = run(Path(args.out), labels=Path(args.labels),
  667|               snapshot=Path(args.snapshot), y_key=args.y)
  668|     print(f"verdict={rep['verdict']}  n_units={rep['n_units']:,}  "
  669|           f"pass={rep['n_pass']}/{rep['n_tests_preregistered']}")
  670|     for key, c in sorted(rep["cells"].items()):
  671|         print(f"  {key:<24} {c['verdict']:<16} "
  672|               f"delta_ho={c['holdout']['delta']}  p={c['p_block_permutation']}  "
  673|               f"n_a={c['holdout']['n_agree']} n_d={c['holdout']['n_disagree']}")
  674|     return 0

### research.evidence.context_attribution:run  (src/research/evidence/context_attribution.py:626-654)
  626| def run(out_dir: Optional[Path] = None, *, labels: Optional[Path] = None,
  627|         snapshot: Optional[Path] = None, y_key: str = "y_R_net") -> dict:
  628|     out_dir = out_dir or OUT_DEFAULT
  629|     labels = labels or LABELS_DEFAULT
  630|     snapshot = snapshot or SNAPSHOT_DEFAULT
  631|     corpus = contract_corpus()   # CH-corpus-ssot: the SSOT corpus
  632| 
  633|     snap = load_snapshot(snapshot)
  634|     rows = unit_rows(labels, snap)
  635|     if not rows:
  636|         raise SystemExit("join produced 0 rows -- labels and snapshot do not share bar indices")
  637| 
  638|     report = measure(rows, y_key=y_key)
  639|     out_dir.mkdir(parents=True, exist_ok=True)
  640|     fp = fingerprint(rows, corpus)
  641|     (out_dir / "population_fingerprint.json").write_text(
  642|         json.dumps(fp, indent=2), encoding="utf-8")
  643|     (out_dir / "split_manifest.json").write_text(
  644|         json.dumps(report["split"], indent=2), encoding="utf-8")
  645|     (out_dir / "metrics.json").write_text(
  646|         json.dumps(report, indent=2, default=str), encoding="utf-8")
  647|     with (out_dir / "ledger.jsonl").open("w", encoding="utf-8", newline="\n") as fh:
  648|         for key, c in report["cells"].items():
  649|             fh.write(json.dumps({"cell": key, **{k: v for k, v in c.items()
  650|                                                  if k != "holdout_stratum_occupancy"}},
  651|                                 default=str) + "\n")
  652|     report["provenance"] = finalize_run(CONTRACT_ID, out_dir)
  653|     report["fingerprint_sha256"] = fp["sha256"]
  654|     return report

### research.evidence.context_attribution:load_snapshot  (src/research/evidence/context_attribution.py:205-238)
  205| def load_snapshot(path: Path) -> dict:
  206|     """`bar_index -> snapshot record`, LIVE rows only.
  207| 
  208|     WARMUP rows carry no engine state and are excluded here rather than filtered downstream, so
  209|     no arm can accidentally treat a null CRT state as a stratum.
  210|     """
  211|     by_bar: dict = {}
  212|     corpus_shas: set = set()
  213|     run_ids: set = set()
  214|     with path.open(encoding="utf-8") as fh:
  215|         for line in fh:
  216|             line = line.strip()
  217|             if not line:
  218|                 continue
  219|             rec = json.loads(line)
  220|             corpus_shas.add(rec.get("corpus_sha256"))
  221|             run_ids.add(rec.get("run_id"))
  222|             if rec.get("phase") != "LIVE":
  223|                 continue
  224|             if not rec.get("crt_state_after"):
  225|                 continue
  226|             by_bar[int(rec["bar_index"])] = rec
  227|     if len(corpus_shas) != 1:
  228|         raise ValueError(f"snapshot mixes {len(corpus_shas)} corpora: {sorted(corpus_shas)}")
  229|     if len(run_ids) != 1:
  230|         raise ValueError(f"snapshot mixes {len(run_ids)} runs: {sorted(run_ids)}")
  231|     sha = corpus_shas.pop()
  232|     ssot_sha = contract_corpus().sha256   # CH-corpus-ssot: compare to the SSOT, not a constant
  233|     if sha != ssot_sha:
  234|         raise ValueError(
  235|             f"snapshot corpus_sha256 {sha} != contract corpus {ssot_sha}. The join is legal "
  236|             "only within one corpus; refusing rather than silently attributing."
  237|         )
  238|     return by_bar

### research.evidence.context_attribution:unit_rows  (src/research/evidence/context_attribution.py:241-279)
  241| def unit_rows(labels_csv: Path, snapshot: dict) -> list:
  242|     """One record per (bar, direction) on the PRIMARY label arm, joined to its snapshot.
  243| 
  244|     Join key is `labels._pos == snapshot.bar_index`. Both are 0-based positions into the same
  245|     corpus file, which is why the corpus sha is checked before any row is emitted.
  246|     """
  247|     import csv as _csv
  248| 
  249|     rows: list = []
  250|     with labels_csv.open(encoding="utf-8", newline="") as fh:
  251|         for rec in _csv.DictReader(fh):
  252|             if rec["sl_geom"] != PRIMARY_SL_GEOM or rec["tie_break"] != PRIMARY_TIE_BREAK:
  253|                 continue
  254|             pos = int(rec["_pos"])
  255|             snap = snapshot.get(pos)
  256|             if snap is None:
  257|                 continue
  258|             try:
  259|                 y_net = float(rec["y_R_net"])
  260|                 y_gross = float(rec["y_R_gross"])
  261|             except (TypeError, ValueError):
  262|                 continue
  263|             if not (math.isfinite(y_net) and math.isfinite(y_gross)):
  264|                 continue
  265|             side = str(rec["direction"]).lower()
  266|             if side not in DIRECTIONS:
  267|                 continue
  268|             rows.append({
  269|                 "bar_index": pos,
  270|                 "decision_ts": rec["timestamp"],
  271|                 "ts": _parse_ts(rec["timestamp"]),
  272|                 "side": side,
  273|                 "stratum": snap["crt_state_after"],
  274|                 "y_R_net": y_net,
  275|                 "y_R_gross": y_gross,
  276|                 "snap": snap,
  277|             })
  278|     rows.sort(key=lambda r: (r["ts"], r["side"]))
  279|     return rows

### research.evidence.context_attribution:measure  (src/research/evidence/context_attribution.py:509-601)
  509| def measure(rows: list, *, y_key: str = "y_R_net", seed: int = 20260829) -> dict:
  510|     train, hold, split = split_rows(rows)
  511|     cells: dict = {}
  512|     pvals: dict = {}
  513| 
  514|     lo_train = long_only_control(train, y_key)
  515|     lo_hold = long_only_control(hold, y_key)
  516| 
  517|     for fam, pred in FAMILIES.items():
  518|         for side in DIRECTIONS:
  519|             key = f"{fam}|{side}"
  520|             tr = delta_within_stratum(train, pred, side, y_key)
  521|             ho = delta_within_stratum(hold, pred, side, y_key)
  522|             ho_marg = delta_marginal(hold, pred, side, y_key)
  523|             cell_seed = int(hashlib.sha256(f"{seed}|{key}".encode()).hexdigest()[:8], 16)
  524|             p = block_permutation_p(hold, pred, side, y_key, ho["delta"], seed=cell_seed)
  525|             shuf = shuffled_context_control(hold, pred, side, y_key, seed=cell_seed)
  526|             pvals[key] = p
  527|             cells[key] = {
  528|                 "family": fam,
  529|                 "direction": side,
  530|                 "train": {k: v for k, v in tr.items() if k != "stratum_occupancy"},
  531|                 "holdout": {k: v for k, v in ho.items() if k != "stratum_occupancy"},
  532|                 "holdout_stratum_occupancy": ho["stratum_occupancy"],
  533|                 "delta_marginal_holdout": ho_marg["delta"],
  534|                 "crt_proxy_component": (
  535|                     None if ho_marg["delta"] is None or ho["delta"] is None
  536|                     else ho_marg["delta"] - ho["delta"]
  537|                 ),
  538|                 "sign_match": (
  539|                     _sign(tr["delta"]) is not None
  540|                     and _sign(tr["delta"]) == _sign(ho["delta"])
  541|                 ),
  542|                 "p_block_permutation": p,
  543|                 "control_shuffled_context": shuf,
  544|                 "control_long_only_holdout": lo_hold["mean"],
  545|             }
  546| 
  547|     survive = benjamini_hochberg(pvals)
  548|     n_pass = 0
  549|     for key, c in cells.items():
  550|         c["bh_fdr_survives"] = survive.get(key, False)
  551|         ho = c["holdout"]
  552|         d = ho["delta"]
  553|         beats_controls = (
  554|             d is not None
  555|             and c["control_shuffled_context"] is not None
  556|             and abs(d) > abs(c["control_shuffled_context"])
  557|             and lo_hold["mean"] is not None
  558|             and abs(d) > abs(lo_hold["mean"])
  559|         )
  560|         powered = ho["n_agree"] >= MIN_CELL_N and ho["n_disagree"] >= MIN_CELL_N
  561|         if not powered:
  562|             c["verdict"] = "INSUFFICIENT"
  563|         elif c["sign_match"] and c["bh_fdr_survives"] and beats_controls:
  564|             c["verdict"] = "DIAGNOSTIC_PASS"
  565|             n_pass += 1
  566|         else:
  567|             c["verdict"] = "DIAGNOSTIC_FAIL"
  568|         c["beats_controls"] = beats_controls
  569|         c["powered"] = powered
  570| 
  571|     multiplicity_artifact = n_pass > PASS_CEILING
  572|     return {
  573|         "contract_id": CONTRACT_ID,
  574|         "sem_id": SEM_ID,
  575|         "authority": "RESEARCH_ONLY",
  576|         "economic_claims_allowed": False,
  577|         "y_key": y_key,
  578|         "k_frozen": K,
  579|         "n_units": len(rows),
  580|         "n_tests_preregistered": len(FAMILIES) * len(DIRECTIONS),
  581|         "n_pass": n_pass,
  582|         "pass_ceiling": PASS_CEILING,
  583|         "multiplicity_artifact_suspected": multiplicity_artifact,
  584|         "verdict": (
  585|             "MULTIPLICITY_ARTIFACT_SUSPECTED" if multiplicity_artifact
  586|             else ("DIAGNOSTIC_PASS" if n_pass else "NO_FAMILY_CLEARS")
  587|         ),
  588|         "controls": {"long_only_train": lo_train, "long_only_holdout": lo_hold},
  589|         "split": split,
  590|         "cells": cells,
  591|         "not": [
  592|             "G001",
  593|             "an economic claim",
  594|             "authority to size",
  595|             "authority to enter context_attribution.promoted_families",
  596|             "a statement about production's executed trades",
  597|             "E>0",
  598|             "F-086 stride holdout",
  599|             "a k sweep",
  600|         ],
  601|     }

### research.evidence.context_attribution:split_rows  (src/research/evidence/context_attribution.py:282-309)
  282| def split_rows(rows: list) -> tuple:
  283|     """Chronological holdout with embargo and purge, on the FROZEN MC-ASYM calendar.
  284| 
  285|     The boundary is WRITTEN to the manifest, not merely declared — F-083 found a contract that
  286|     declared a split its run never executed, and the fix is that the run emits what it used.
  287|     """
  288|     embargo = timedelta(minutes=_BAR_MINUTES * EMBARGO_BARS)
  289|     purge = timedelta(minutes=_BAR_MINUTES * HORIZON_BARS)
  290|     train_last = HOLDOUT_START - max(embargo, purge)
  291|     train = [r for r in rows if r["ts"] <= train_last]
  292|     hold = [r for r in rows if r["ts"] >= HOLDOUT_START]
  293|     dropped = [r for r in rows if train_last < r["ts"] < HOLDOUT_START]
  294|     manifest = {
  295|         "contract_id": CONTRACT_ID,
  296|         "scheme": "single_holdout_chronologic",
  297|         "holdout_start": HOLDOUT_START.isoformat(sep=" "),
  298|         "train_last_allowed": train_last.isoformat(sep=" "),
  299|         "embargo_bars": EMBARGO_BARS,
  300|         "purge_horizon_bars": HORIZON_BARS,
  301|         "n_train": len(train),
  302|         "n_holdout": len(hold),
  303|         "n_embargo_dropped": len(dropped),
  304|         "first_holdout_bar_index": min((r["bar_index"] for r in hold), default=None),
  305|         "last_train_bar_index": max((r["bar_index"] for r in train), default=None),
  306|         "calendar_source": "research.evidence.asymmetry_contract (frozen, shared with MC-ASYM/MAGPRIOR/MRPRIOR/VCRTPRIOR)",
  307|         "f086_stride_spent": False,
  308|     }
  309|     return train, hold, manifest

### research.evidence.context_attribution:long_only_control  (src/research/evidence/context_attribution.py:476-484)
  476| def long_only_control(rows: list, y_key: str) -> dict:
  477|     """Passive same-direction exposure. THE binding control, not zero.
  478| 
  479|     XAUUSD rose across this corpus. F-086 measured positive cell counts collapsing 65->8,
  480|     56->1 and 2->0 once controlled against passive long exposure, which is why a delta must
  481|     beat this rather than beat zero.
  482|     """
  483|     ys = [r[y_key] for r in rows if r["side"] == "long"]
  484|     return {"n": len(ys), "mean": _mean(ys)}
STUBS (callees outside this flow - signature + first docstring line only)
- research.evidence.asymmetry_contract:contract_corpus  src/research/evidence/asymmetry_contract.py:28  `def contract_corpus() -> AdmittedCorpus:`  - The contract's corpus, from the SSOT (CH-corpus-ssot 2026-10-08). Replaces the former
- research.evidence.context_attribution:fingerprint  src/research/evidence/context_attribution.py:604  `def fingerprint(rows: list, corpus=None) -> dict:`
- research.evidence.run_close_out:finalize_run  src/research/evidence/run_close_out.py:77  `def finalize_run(contract_id: str, out_dir: Path, *,`  - Write mt00 (measured), mt01 (honestly unrun), and a run manifest. Returns a summary.
- research.evidence.asymmetry_contract:_parse_ts  src/research/evidence/asymmetry_contract.py:44  `def _parse_ts(raw: Any) -> datetime:`
- research.evidence.context_attribution:delta_within_stratum  src/research/evidence/context_attribution.py:348  `def delta_within_stratum(rows: list, predicate, side: str, y_key: str) -> dict:`  - PRIMARY. Overlay computed inside each CRT stratum on STRATUM-CENTERED y, then
- research.evidence.context_attribution:delta_marginal  src/research/evidence/context_attribution.py:412  `def delta_marginal(rows: list, predicate, side: str, y_key: str) -> dict:`  - DIAGNOSTIC. The same overlay ignoring strata.
- research.evidence.context_attribution:block_permutation_p  src/research/evidence/context_attribution.py:426  `def block_permutation_p(rows: list, predicate, side: str, y_key: str,`  - Two-sided p from a BLOCK permutation null (block = 40 bars, 199 permutations).
- research.evidence.context_attribution:shuffled_context_control  src/research/evidence/context_attribution.py:460  `def shuffled_context_control(rows: list, predicate, side: str, y_key: str, *, seed: int) -> Optional[float]:`  - Permute the context WITHIN each stratum. The exact null for `delta_within_stratum`:
- research.evidence.magnitude_prior:_sign  src/research/evidence/magnitude_prior.py:168  `def _sign(x: float | None) -> int | None:`
- research.evidence.context_attribution:benjamini_hochberg  src/research/evidence/context_attribution.py:487  `def benjamini_hochberg(pvals: dict, q: float = BH_Q) -> dict:`  - BH-FDR survival flags over the pre-registered family of tests.
TRIVIAL (omitted, <= 4 lines): _mean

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


============================== PACKET B-0203 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0203 (tier B) - root research.evidence.driver:DriverConfig.from_dict
- Intended behaviour (spec):
  [research.evidence.driver] (authority: src/research/evidence/driver.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Load the four projections and emit an evidence report.
  - JSONL is the system of record. When the parquet sidecar is FRESH we read it for column pruning; otherwise `iter_records` falls back to JSONL.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): DriverConfig.from_dict
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-081: The Visual CRT trade object (chart-visible pool -> sweep -> F-074 directional displacement) carries NO directional edge on XAUUSD — both pre
- F-083: A sealed measurement contract declared an OOS split and two control benchmarks and its run executed neither — 1 of 8 declared evidence artif
- F-090: A frozen t=0 mother-range inside-close trade (SEM-026) meets its diagnostic holdout gate on XAUUSD M15 and still grants no economic authorit
- F-095: Sealed Sujan nested veto chain (SEM-031 / MC-SUJAN-XAUUSD-M15-V1) is a powered REJECT on XAUUSD M15 — gross ≈0, net negative; SEM-023 never 

CODE (only these functions are under review; STUBS are context only)
### research.evidence.driver:DriverConfig.from_dict  (src/research/evidence/driver.py:38-48)
   38|     def from_dict(cls, d: dict) -> "DriverConfig":
   39|         k = require_all(
   40|             d, ["out_dir", "question", "atlas", "max_rows"],
   41|             section_name="evidence.driver", consumer="DriverConfig",
   42|         )
   43|         return cls(
   44|             out_dir=Path(k["out_dir"]),
   45|             question=None if k["question"] is None else str(k["question"]),
   46|             atlas=None if k["atlas"] is None else str(k["atlas"]),
   47|             max_rows=None if k["max_rows"] is None else int(k["max_rows"]),
   48|         )
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.strict_config:require_all  src/config_layer/strict_config.py:109  `def require_all(`  - Return ``{key: section[key]}`` for every key; raise once listing ALL absent keys.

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


============================== PACKET B-0204 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0204 (tier B) - root research.evidence.__main__:main
- Intended behaviour (spec):
  [research.evidence.driver] (authority: src/research/evidence/driver.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Load the four projections and emit an evidence report.
  - JSONL is the system of record. When the parquet sidecar is FRESH we read it for column pruning; otherwise `iter_records` falls back to JSONL.
  [research.evidence.queries] (authority: src/research/evidence/queries.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Named evidence queries over column maps.
  - Input is a dict[str, list] of equal length (already flattened `features.*` keys). Output is EvidenceRecord list. No model. No re-detection. No new market formula.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _n -> _grain_check [i] -> join_cols [i] -> run_named [i] -> feature_effectiveness -> _as_float_y -> _y_tp1 -> _col
- Called from: research.evidence.asymmetry_contract:pair_rows, research.evidence.atlases:_n, research.evidence.atlases:_side_series, research.evidence.atlases:_ts_series, research.evidence.atlases:_value_bundle
KNOWN (already recorded - do NOT re-report these):
- F-081: The Visual CRT trade object (chart-visible pool -> sweep -> F-074 directional displacement) carries NO directional edge on XAUUSD — both pre
- F-083: A sealed measurement contract declared an OOS split and two control benchmarks and its run executed neither — 1 of 8 declared evidence artif
- F-090: A frozen t=0 mother-range inside-close trade (SEM-026) meets its diagnostic holdout gate on XAUUSD M15 and still grants no economic authorit
- F-095: Sealed Sujan nested veto chain (SEM-031 / MC-SUJAN-XAUUSD-M15-V1) is a powered REJECT on XAUUSD M15 — gross ≈0, net negative; SEM-023 never 

CODE (only these functions are under review; STUBS are context only)
### research.evidence.driver:_grain_check  (src/research/evidence/driver.py:93-107)
   93| def _grain_check(opp: dict[str, list], lab: dict[str, list]) -> dict[str, Any]:
   94|     ots = [str(x) for x in (opp.get("timestamp") or [])]
   95|     lts = [str(x) for x in (lab.get("decision_ts") or lab.get("timestamp") or [])]
   96|     unique_ts = len(set(ots))
   97|     n_opp, n_lab = len(ots), len(lts)
   98|     return {
   99|         "opportunities_n": n_opp,
  100|         "clean_labels_n": n_lab,
  101|         "unique_timestamps": unique_ts,
  102|         "bar_x_direction_matches": bool(
  103|             unique_ts and n_opp == unique_ts * 2 and n_lab == n_opp
  104|         ),
  105|         "timestamp_overlap": len(set(ots) & set(lts)),
  106|         "join": "legal",
  107|     }

### research.evidence.queries:join_cols  (src/research/evidence/queries.py:137-168)
  137| def join_cols(opp_cols: dict[str, list], lab_cols: dict[str, list]) -> dict[str, list]:
  138|     """Same legal join as join_ledger, over already-flattened column maps."""
  139|     assert_join("opportunities", "clean_labels")
  140|     ts = lab_cols.get("decision_ts") or lab_cols.get("timestamp") or []
  141|     inst = lab_cols.get("instrument") or []
  142|     side = lab_cols.get("side") or lab_cols.get("direction") or []
  143|     index: dict[tuple, int] = {}
  144|     for i in range(len(ts)):
  145|         index[(str(ts[i]), str(inst[i] if i < len(inst) else ""), str(side[i] if i < len(side) else "").lower())] = i
  146|     ots = opp_cols.get("timestamp") or opp_cols.get("decision_ts") or []
  147|     oinst = opp_cols.get("instrument") or []
  148|     odir = opp_cols.get("direction") or opp_cols.get("side") or []
  149|     keep_o: list[int] = []
  150|     keep_l: list[int] = []
  151|     for i in range(len(ots)):
  152|         key = (
  153|             str(ots[i]),
  154|             str(oinst[i] if i < len(oinst) else ""),
  155|             str(odir[i] if i < len(odir) else "").lower(),
  156|         )
  157|         j = index.get(key)
  158|         if j is None:
  159|             continue
  160|         keep_o.append(i)
  161|         keep_l.append(j)
  162|     merged: dict[str, list] = {}
  163|     for k, v in opp_cols.items():
  164|         merged[k] = [v[i] for i in keep_o]
  165|     for k, v in lab_cols.items():
  166|         if k not in merged:
  167|             merged[k] = [v[j] for j in keep_l]
  168|     return merged

### research.evidence.queries:run_named  (src/research/evidence/queries.py:720-778)
  720| def run_named(
  721|     name: str,
  722|     *,
  723|     lab: dict[str, list] | None = None,
  724|     tel: dict[str, list] | None = None,
  725|     ev: dict[str, list] | None = None,
  726| ) -> list[EvidenceRecord]:
  727|     if name == "census":
  728|         assert lab is not None
  729|         return feature_effectiveness(lab)
  730|     if name == "regimes":
  731|         assert lab is not None
  732|         return regime_discovery(lab)
  733|     if name == "quality":
  734|         assert lab is not None
  735|         return opportunity_quality(lab)
  736|     if name == "exits":
  737|         assert lab is not None
  738|         return exit_research(lab)
  739|     if name == "lifecycle":
  740|         assert tel is not None
  741|         return candidate_lifecycle(tel, ev)
  742|     if name == "ontology":
  743|         assert lab is not None
  744|         return ontology_validation(lab)
  745|     if name == "graph":
  746|         assert lab is not None
  747|         return evidence_graph(lab, ev, tel)
  748|     if name in ("leakage", "state_value", "asymmetry"):
  749|         from research.evidence.atlases import (
  750|             asymmetry_atlas,
  751|             leakage_atlas,
  752|             state_value_surface,
  753|         )
  754|         assert lab is not None
  755|         if name == "leakage":
  756|             return leakage_atlas(lab)
  757|         if name == "state_value":
  758|             return state_value_surface(lab)
  759|         return asymmetry_atlas(lab)
  760|     recs: list[EvidenceRecord] = []
  761|     if lab is not None:
  762|         recs.extend(feature_effectiveness(lab))
  763|         recs.extend(regime_discovery(lab))
  764|         recs.extend(opportunity_quality(lab))
  765|         recs.extend(exit_research(lab))
  766|         recs.extend(ontology_validation(lab))
  767|         recs.extend(evidence_graph(lab, ev, tel))
  768|         from research.evidence.atlases import (
  769|             asymmetry_atlas,
  770|             leakage_atlas,
  771|             state_value_surface,
  772|         )
  773|         recs.extend(leakage_atlas(lab))
  774|         recs.extend(state_value_surface(lab))
  775|         recs.extend(asymmetry_atlas(lab))
  776|     if tel is not None:
  777|         recs.extend(candidate_lifecycle(tel, ev))
  778|     return recs

### research.evidence.queries:feature_effectiveness  (src/research/evidence/queries.py:172-279)
  172| def feature_effectiveness(cols: dict[str, list]) -> list[EvidenceRecord]:
  173|     y = _as_float_y(_y_tp1(cols))
  174|     n = len(y)
  175|     recs: list[EvidenceRecord] = []
  176|     feat_names = sorted(
  177|         k[len("features."):]
  178|         for k in cols
  179|         if k.startswith("features.") and k[len("features."):] not in OHLC_LEVEL_FEATURES
  180|     )
  181|     ranked: list[tuple[float, EvidenceRecord]] = []
  182|     for name in feat_names:
  183|         series = cols[f"features.{name}"]
  184|         pairs = [(i, x) for i, x in _finite_at(series) if y[i] is not None]
  185|         coverage = len(pairs) / n if n else 0.0
  186|         if len(pairs) < 30:
  187|             recs.append(EvidenceRecord(
  188|                 question=f"feature effectiveness: {name}",
  189|                 surface="clean_labels",
  190|                 n=len(pairs),
  191|                 effect_name="coverage",
  192|                 effect_size=coverage,
  193|                 confidence="INSUFFICIENT",
  194|                 candidate_finding=f"{name} coverage={coverage:.3f} n={len(pairs)} — too small to contrast.",
  195|                 extra={"feature": name, "contaminated": name in CONTAMINATED_FEATURES},
  196|             ))
  197|             continue
  198|         vals = [p[1] for p in pairs]
  199|         ys = [float(y[p[0]]) for p in pairs]
  200|         unique = sorted(set(vals))
  201|         extra = {
  202|             "feature": name,
  203|             "coverage": round(coverage, 4),
  204|             "p10": _pct(vals, 10),
  205|             "p90": _pct(vals, 90),
  206|             "contaminated": CONTAMINATED_FEATURES.get(name),
  207|         }
  208|         if len(unique) <= 6:
  209|             buckets: dict[float, list[float]] = defaultdict(list)
  210|             for v, yy in zip(vals, ys):
  211|                 buckets[v].append(yy)
  212|             levels = {
  213|                 str(k): {"n": len(vs), "y_tp1": round(_mean(vs) or 0.0, 4)}
  214|                 for k, vs in sorted(buckets.items(), key=lambda kv: -len(kv[1]))
  215|             }
  216|             powered = [c["y_tp1"] for c in levels.values() if c["n"] >= 30]
  217|             delta = (max(powered) - min(powered)) if len(powered) >= 2 else 0.0
  218|             extra["levels"] = levels
  219|             extra["split"] = "categorical"
  220|             effect_name = "y_tp1_spread_across_levels"
  221|         else:
  222|             med = median(vals)
  223|             hi = [yy for v, yy in zip(vals, ys) if v > med]
  224|             lo = [yy for v, yy in zip(vals, ys) if v <= med]
  225|             r_hi = _mean(hi) or 0.0
  226|             r_lo = _mean(lo) or 0.0
  227|             delta = r_hi - r_lo
  228|             extra.update({
  229|                 "n_hi": len(hi),
  230|                 "n_lo": len(lo),
  231|                 "median": med,
  232|                 "y_tp1_hi": round(r_hi, 4),
  233|                 "y_tp1_lo": round(r_lo, 4),
  234|                 "split": "median",
  235|             })
  236|             effect_name = "y_tp1_hi_minus_lo"
  237|         caveats = []
  238|         if name in CONTAMINATED_FEATURES:
  239|             caveats.append(CONTAMINATED_FEATURES[name])
  240|         if extra.get("split") == "categorical":
  241|             finding = (
  242|                 f"{name}: coverage={coverage:.3f}, categorical spread Δy_tp1={delta:+.4f} "
  243|                 f"across {len(extra['levels'])} levels."
  244|             )
  245|         else:
  246|             finding = (
  247|                 f"{name}: coverage={coverage:.3f}, median-split Δy_tp1={delta:+.4f} "
  248|                 f"(hi {extra['y_tp1_hi']:.3f} n={extra['n_hi']} / lo {extra['y_tp1_lo']:.3f} n={extra['n_lo']})."
  249|             )
  250|         if name in CONTAMINATED_FEATURES:
  251|             finding += " CONTAMINATED — not skill evidence."
  252|         rec = EvidenceRecord(
  253|             question=f"feature effectiveness: {name}",
  254|             surface="clean_labels",
  255|             n=len(pairs),
  256|             effect_name=effect_name,
  257|             effect_size=delta,
  258|             confidence=contrast_confidence(len(pairs), abs(delta)),
  259|             candidate_finding=finding,
  260|             caveats=caveats,
  261|             extra=extra,
  262|         )
  263|         ranked.append((abs(delta), rec))
  264|     ranked.sort(key=lambda t: t[0], reverse=True)
  265|     recs.extend(r for _, r in ranked)
  266|     recs.insert(0, EvidenceRecord(
  267|         question="feature effectiveness census",
  268|         surface="clean_labels",
  269|         n=n,
  270|         effect_name="features_enumerated",
  271|         effect_size=float(len(feat_names)),
  272|         confidence=descriptive_confidence(n),
  273|         candidate_finding=(
  274|             f"Enumerated {len(feat_names)} non-OHLC features on n={n}. "
  275|             "Largest |Δy_tp1| is evidence of association, not of a model."
  276|         ),
  277|         extra={"features": feat_names, "top": [r.extra.get("feature") for _, r in ranked[:8]]},
  278|     ))
  279|     return recs

### research.evidence.queries:_as_float_y  (src/research/evidence/queries.py:78-88)
   78| def _as_float_y(y: Sequence[Any]) -> list[float | None]:
   79|     out: list[float | None] = []
   80|     for v in y:
   81|         if v is None:
   82|             out.append(None)
   83|             continue
   84|         try:
   85|             out.append(float(v))
   86|         except (TypeError, ValueError):
   87|             out.append(None)
   88|     return out
STUBS (callees outside this flow - signature + first docstring line only)
- research.evidence.catalog:assert_join  src/research/evidence/catalog.py:134  `def assert_join(*surface_ids: str) -> None:`  - Refuse a 1:1 join that would invent a shared lifecycle the files do not have.
- research.evidence.queries:regime_discovery  src/research/evidence/queries.py:293  `def regime_discovery(cols: dict[str, list]) -> list[EvidenceRecord]:`
- research.evidence.queries:opportunity_quality  src/research/evidence/queries.py:333  `def opportunity_quality(cols: dict[str, list]) -> list[EvidenceRecord]:`
- research.evidence.queries:exit_research  src/research/evidence/queries.py:399  `def exit_research(cols: dict[str, list]) -> list[EvidenceRecord]:`
- research.evidence.queries:candidate_lifecycle  src/research/evidence/queries.py:480  `def candidate_lifecycle(tel_cols: dict[str, list], ev_cols: dict[str, list] | None = None) -> list[EvidenceRecord]:`
- research.evidence.queries:ontology_validation  src/research/evidence/queries.py:578  `def ontology_validation(cols: dict[str, list]) -> list[EvidenceRecord]:`
- research.evidence.queries:evidence_graph  src/research/evidence/queries.py:637  `def evidence_graph(`
- research.evidence.atlases:leakage_atlas  src/research/evidence/atlases.py:122  `def leakage_atlas(cols: dict[str, list]) -> list[EvidenceRecord]:`
- research.evidence.atlases:state_value_surface  src/research/evidence/atlases.py:219  `def state_value_surface(cols: dict[str, list]) -> list[EvidenceRecord]:`
- research.evidence.atlases:asymmetry_atlas  src/research/evidence/atlases.py:322  `def asymmetry_atlas(cols: dict[str, list]) -> list[EvidenceRecord]:`
- research.evidence.queries:_finite_at  src/research/evidence/queries.py:32  `def _finite_at(vals: Sequence[Any]) -> list[tuple[int, float]]:`
- research.evidence.queries:_pct  src/research/evidence/queries.py:51  `def _pct(xs: Sequence[float], p: float) -> float | None:`
TRIVIAL (omitted, <= 4 lines): _n, _y_tp1, _col

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
median, research.evidence.records.EvidenceRecord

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


============================== PACKET B-0205 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0205 (tier B) - root research.evidence.magnitude_prior:main
- Intended behaviour (spec):
  [research.evidence.magnitude_prior] (authority: src/research/evidence/magnitude_prior.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - MC-MAGPRIOR-XAUUSD-M15-V1 — trend_bias as magnitude/time prior on a given side.
  - Object frozen in docs/research/magnitude_prior_object.md. Do not retune PRIMARY after seeing y. Not SEM-027. Not a side picker.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): verdict -> overlay_weighted_mean [i] -> fingerprint [i]
- Called from: research.evidence.magnitude_prior:measure, research.evidence.magnitude_prior:run
KNOWN (already recorded - do NOT re-report these):
- F-092: Sealed magnitude/time prior (SEM-028) keeps agree-side MFE lift and faster time-to-MFE on holdout

CODE (only these functions are under review; STUBS are context only)
### research.evidence.magnitude_prior:verdict  (src/research/evidence/magnitude_prior.py:178-185)
  178| def verdict(train_c: dict, hold_c: dict) -> str:
  179|     if hold_c["agree"]["n"] < 30 or hold_c["disagree"]["n"] < 30:
  180|         return "INSUFFICIENT"
  181|     if _sign(train_c["contrast"]) is None or _sign(hold_c["contrast"]) is None:
  182|         return "INSUFFICIENT"
  183|     if _sign(train_c["contrast"]) == _sign(hold_c["contrast"]):
  184|         return "DIAGNOSTIC_PASS"
  185|     return "DIAGNOSTIC_FAIL"

### research.evidence.magnitude_prior:overlay_weighted_mean  (src/research/evidence/magnitude_prior.py:148-165)
  148| def overlay_weighted_mean(rows: list[dict], k: float = OVERLAY_K) -> dict[str, Any]:
  149|     """Diagnostic size overlay. Not PRIMARY. k frozen."""
  150|     ys: list[float] = []
  151|     ws: list[float] = []
  152|     for r in rows:
  153|         if r.get("agree") is None:
  154|             continue
  155|         y = r.get("y_mfe_r")
  156|         if y is None:
  157|             continue
  158|         w = (1.0 + k) if r["agree"] else (1.0 - k)
  159|         ys.append(float(y))
  160|         ws.append(w)
  161|     if not ys:
  162|         return {"k": k, "n": 0, "e_y": None, "e_w_y": None}
  163|     e_y = _mean(ys)
  164|     e_wy = sum(w * y for w, y in zip(ws, ys)) / len(ys)
  165|     return {"k": k, "n": len(ys), "e_y": e_y, "e_w_y": e_wy, "delta": None if e_y is None else e_wy - e_y}

### research.evidence.magnitude_prior:fingerprint  (src/research/evidence/magnitude_prior.py:188-204)
  188| def fingerprint(rows: list[dict], corpus) -> dict[str, Any]:
  189|     h = hashlib.sha256(corpus_fingerprint_prefix(corpus) + f"{CONTRACT_ID}|".encode())
  190|     for r in rows:
  191|         h.update(
  192|             f"{r['instrument']}|{r['decision_ts']}|{r['side']}|{r['y_mfe_r']:.10f}".encode()
  193|         )
  194|     return {
  195|         "contract_id": CONTRACT_ID,
  196|         "n": len(rows),
  197|         "sha256": h.hexdigest(),
  198|         "dataset_id": corpus.dataset_id,
  199|         "corpus_sha256": corpus.sha256,
  200|         "population_hash_inputs": [
  201|             "dataset_id", "corpus_sha256", "contract_id",
  202|             "instrument", "decision_ts", "side", "y_mfe_r",
  203|         ],
  204|     }
STUBS (callees outside this flow - signature + first docstring line only)
- research.evidence.magnitude_prior:_sign  src/research/evidence/magnitude_prior.py:168  `def _sign(x: float | None) -> int | None:`
- research.evidence.queries:_mean  src/research/evidence/queries.py:46  `def _mean(xs: Iterable[float]) -> float | None:`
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


============================== PACKET B-0206 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0206 (tier B) - root research.evidence.magnitude_prior:main
- Intended behaviour (spec):
  [research.evidence.magnitude_prior] (authority: src/research/evidence/magnitude_prior.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - MC-MAGPRIOR-XAUUSD-M15-V1 — trend_bias as magnitude/time prior on a given side.
  - Object frozen in docs/research/magnitude_prior_object.md. Do not retune PRIMARY after seeing y. Not SEM-027. Not a side picker.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> run -> measure -> unit_rows -> _tb_sign -> _agree -> split_rows -> _arm_cells
- Called from: research.evidence.mother_range_prior:unit_rows, research.evidence.rnet_overlay:measure, research.evidence.rnet_overlay:unit_rows, research.evidence.visual_crt_prior:_label_lookup, research.evidence.visual_crt_prior:unit_rows
KNOWN (already recorded - do NOT re-report these):
- F-092: Sealed magnitude/time prior (SEM-028) keeps agree-side MFE lift and faster time-to-MFE on holdout

CODE (only these functions are under review; STUBS are context only)
### research.evidence.magnitude_prior:main  (src/research/evidence/magnitude_prior.py:281-293)
  281| def main() -> int:
  282|     import argparse
  283|     p = argparse.ArgumentParser(description="MC-MAGPRIOR-XAUUSD-M15-V1 single-pass holdout")
  284|     p.add_argument("--out", default=str(OUT_DEFAULT))
  285|     args = p.parse_args()
  286|     report = run(Path(args.out))
  287|     print(
  288|         f"arm_s={report['arm_s']['verdict']} "
  289|         f"arm_t={report['arm_t']['verdict']} "
  290|         f"holdout_s_contrast={report['arm_s']['holdout']['contrast']} "
  291|         f"holdout_t_contrast={report['arm_t']['holdout']['contrast']}"
  292|     )
  293|     return 0

### research.evidence.magnitude_prior:run  (src/research/evidence/magnitude_prior.py:257-278)
  257| def run(out_dir: Path | None = None) -> dict[str, Any]:
  258|     out_dir = out_dir or OUT_DEFAULT
  259|     corpus = contract_corpus()   # CH-corpus-ssot: the SSOT corpus
  260|     cols = _load_cols(SURFACES["clean_labels"], None)
  261|     report = measure(cols)
  262|     rows = unit_rows(cols)
  263|     out_dir.mkdir(parents=True, exist_ok=True)
  264|     fp = fingerprint(rows, corpus)
  265|     (out_dir / "population_fingerprint.json").write_text(
  266|         json.dumps(fp, indent=2), encoding="utf-8"
  267|     )
  268|     (out_dir / "split_manifest.json").write_text(
  269|         json.dumps(report["split"], indent=2), encoding="utf-8"
  270|     )
  271|     (out_dir / "metrics.json").write_text(
  272|         json.dumps(report, indent=2, default=str), encoding="utf-8"
  273|     )
  274|     # mt00/mt01/run_manifest: measured, not asserted. See research/evidence/provenance.py for why
  275|     # the previous hardcoded {"status": "UNRUN"} write was a silent gap rather than an honest one.
  276|     report["provenance"] = finalize_run(CONTRACT_ID, out_dir)
  277|     report["fingerprint_sha256"] = fp["sha256"]
  278|     return report

### research.evidence.magnitude_prior:measure  (src/research/evidence/magnitude_prior.py:207-254)
  207| def measure(cols: dict[str, list]) -> dict[str, Any]:
  208|     rows = unit_rows(cols)
  209|     train, hold, split = split_rows(rows)
  210|     tr_s = _arm_cells(train, "y_mfe_r")
  211|     ho_s = _arm_cells(hold, "y_mfe_r")
  212|     tr_t = _arm_cells(train, "y_time_to_mfe")
  213|     ho_t = _arm_cells(hold, "y_time_to_mfe")
  214|     return {
  215|         "contract_id": CONTRACT_ID,
  216|         "sem_id": SEM_ID,
  217|         "authority": "RESEARCH_ONLY",
  218|         "economic_claims_allowed": False,
  219|         "p_goal_04_opened": False,
  220|         "side_picker": False,
  221|         "sem027_primary_retuned": False,
  222|         "arm_s": {
  223|             "y": "y_mfe_r",
  224|             "train": tr_s,
  225|             "holdout": ho_s,
  226|             "sign_match": _sign(tr_s["contrast"]) == _sign(ho_s["contrast"]),
  227|             "verdict": verdict(tr_s, ho_s),
  228|         },
  229|         "arm_t": {
  230|             "y": "y_time_to_mfe",
  231|             "train": tr_t,
  232|             "holdout": ho_t,
  233|             "sign_match": _sign(tr_t["contrast"]) == _sign(ho_t["contrast"]),
  234|             "verdict": verdict(tr_t, ho_t),
  235|         },
  236|         "overlay_diagnostic": {
  237|             "train": overlay_weighted_mean(train),
  238|             "holdout": overlay_weighted_mean(hold),
  239|             "not_primary": True,
  240|         },
  241|         "n_units": len(rows),
  242|         "split": split,
  243|         "not": [
  244|             "side picker",
  245|             "SEM-027 ΔMFE PRIMARY",
  246|             "trade PnL",
  247|             "G001",
  248|             "P-GOAL-04",
  249|             "y_R_net size overlay",
  250|             "F-086 stride holdout",
  251|             "session/hour PRIMARY",
  252|             "overlay k as PRIMARY",
  253|         ],
  254|     }

### research.evidence.magnitude_prior:unit_rows  (src/research/evidence/magnitude_prior.py:56-86)
   56| def unit_rows(cols: dict[str, list]) -> list[dict[str, Any]]:
   57|     """One record per (timestamp, side) with finite y_mfe_r. PRIMARY drops tb=0."""
   58|     ts = _col(cols, "decision_ts", "timestamp") or []
   59|     side = [str(s or "").lower() for s in (_col(cols, "side", "direction") or [])]
   60|     mfe = _as_float_y(_col(cols, "y_mfe_r", "path_mfe_r") or [])
   61|     ttm = _as_float_y(_col(cols, "y_time_to_mfe") or [])
   62|     tb_raw = _col(cols, "features.trend_bias") or []
   63|     inst = _col(cols, "instrument") or []
   64|     rows: list[dict[str, Any]] = []
   65|     n = len(ts)
   66|     for i in range(n):
   67|         if i >= len(mfe) or mfe[i] is None:
   68|             continue
   69|         s = side[i] if i < len(side) else ""
   70|         tb = _tb_sign(tb_raw[i] if i < len(tb_raw) else None)
   71|         if tb is None:
   72|             continue
   73|         agree = _agree(s, tb)
   74|         rec = {
   75|             "decision_ts": str(ts[i]),
   76|             "ts": _parse_ts(ts[i]),
   77|             "instrument": str(inst[i] if i < len(inst) else "XAUUSD"),
   78|             "side": s,
   79|             "trend_bias": tb,
   80|             "agree": agree,
   81|             "y_mfe_r": float(mfe[i]),
   82|             "y_time_to_mfe": ttm[i] if i < len(ttm) else None,
   83|         }
   84|         rows.append(rec)
   85|     rows.sort(key=lambda r: (r["ts"], r["side"]))
   86|     return rows

### research.evidence.magnitude_prior:_tb_sign  (src/research/evidence/magnitude_prior.py:34-43)
   34| def _tb_sign(raw: Any) -> int | None:
   35|     if raw is None:
   36|         return None
   37|     try:
   38|         x = float(raw)
   39|     except (TypeError, ValueError):
   40|         return None
   41|     if x != x or x == 0:
   42|         return 0
   43|     return 1 if x > 0 else -1

### research.evidence.magnitude_prior:_agree  (src/research/evidence/magnitude_prior.py:46-53)
   46| def _agree(side: str, tb: int) -> bool | None:
   47|     if tb == 0:
   48|         return None
   49|     if side == "long":
   50|         return tb == 1
   51|     if side == "short":
   52|         return tb == -1
   53|     return None

### research.evidence.magnitude_prior:split_rows  (src/research/evidence/magnitude_prior.py:89-108)
   89| def split_rows(rows: list[dict[str, Any]]) -> tuple[list[dict], list[dict], dict]:
   90|     embargo = timedelta(minutes=_BAR_MINUTES * EMBARGO_BARS)
   91|     purge = timedelta(minutes=_BAR_MINUTES * HORIZON_BARS)
   92|     train_last = HOLDOUT_START - max(embargo, purge)
   93|     train = [r for r in rows if r["ts"] <= train_last]
   94|     hold = [r for r in rows if r["ts"] >= HOLDOUT_START]
   95|     dropped = [r for r in rows if train_last < r["ts"] < HOLDOUT_START]
   96|     manifest = {
   97|         "holdout_start": HOLDOUT_START.isoformat(sep=" "),
   98|         "train_last_allowed": train_last.isoformat(sep=" "),
   99|         "embargo_bars": EMBARGO_BARS,
  100|         "purge_horizon_bars": HORIZON_BARS,
  101|         "n_train": len(train),
  102|         "n_holdout": len(hold),
  103|         "n_embargo_dropped": len(dropped),
  104|         "f086_stride_spent": False,
  105|         "sem027_primary_not_retuned": True,
  106|         "overlay_k_not_primary": OVERLAY_K,
  107|     }
  108|     return train, hold, manifest

### research.evidence.magnitude_prior:_arm_cells  (src/research/evidence/magnitude_prior.py:111-145)
  111| def _arm_cells(rows: list[dict], y_key: str) -> dict[str, Any]:
  112|     agree_xs: list[float] = []
  113|     disag_xs: list[float] = []
  114|     n_zero = 0
  115|     n_null_y = 0
  116|     for r in rows:
  117|         y = r.get(y_key)
  118|         if y is None:
  119|             n_null_y += 1
  120|             continue
  121|         if r.get("agree") is None:
  122|             n_zero += 1
  123|             continue
  124|         (agree_xs if r["agree"] else disag_xs).append(float(y))
  125|     ea, ed = _mean(agree_xs), _mean(disag_xs)
  126|     contrast = None if ea is None or ed is None else ea - ed
  127|     pos_a = [x for x in agree_xs if x > 0]
  128|     pos_d = [x for x in disag_xs if x > 0]
  129|     return {
  130|         "agree": {
  131|             "n": len(agree_xs),
  132|             "mean": ea,
  133|             "p_gt_0": (sum(1 for x in agree_xs if x > 0) / len(agree_xs)) if agree_xs else None,
  134|             "e_given_gt_0": _mean(pos_a),
  135|         },
  136|         "disagree": {
  137|             "n": len(disag_xs),
  138|             "mean": ed,
  139|             "p_gt_0": (sum(1 for x in disag_xs if x > 0) / len(disag_xs)) if disag_xs else None,
  140|             "e_given_gt_0": _mean(pos_d),
  141|         },
  142|         "contrast": contrast,
  143|         "n_trend_zero_or_unknown": n_zero,
  144|         "n_null_y": n_null_y,
  145|     }
STUBS (callees outside this flow - signature + first docstring line only)
- research.evidence.asymmetry_contract:contract_corpus  src/research/evidence/asymmetry_contract.py:28  `def contract_corpus() -> AdmittedCorpus:`  - The contract's corpus, from the SSOT (CH-corpus-ssot 2026-10-08). Replaces the former
- research.evidence.driver:_load_cols  src/research/evidence/driver.py:78  `def _load_cols(surf: Surface, max_rows: int | None) -> dict[str, list]:`
- research.evidence.magnitude_prior:fingerprint  src/research/evidence/magnitude_prior.py:188  `def fingerprint(rows: list[dict], corpus) -> dict[str, Any]:`
- research.evidence.run_close_out:finalize_run  src/research/evidence/run_close_out.py:77  `def finalize_run(contract_id: str, out_dir: Path, *,`  - Write mt00 (measured), mt01 (honestly unrun), and a run manifest. Returns a summary.
- research.evidence.magnitude_prior:_sign  src/research/evidence/magnitude_prior.py:168  `def _sign(x: float | None) -> int | None:`
- research.evidence.magnitude_prior:verdict  src/research/evidence/magnitude_prior.py:178  `def verdict(train_c: dict, hold_c: dict) -> str:`
- research.evidence.magnitude_prior:overlay_weighted_mean  src/research/evidence/magnitude_prior.py:148  `def overlay_weighted_mean(rows: list[dict], k: float = OVERLAY_K) -> dict[str, Any]:`  - Diagnostic size overlay. Not PRIMARY. k frozen.
- research.evidence.queries:_col  src/research/evidence/queries.py:64  `def _col(cols: dict[str, list], *names: str) -> list | None:`
- research.evidence.queries:_as_float_y  src/research/evidence/queries.py:78  `def _as_float_y(y: Sequence[Any]) -> list[float | None]:`
- research.evidence.asymmetry_contract:_parse_ts  src/research/evidence/asymmetry_contract.py:44  `def _parse_ts(raw: Any) -> datetime:`
- research.evidence.queries:_mean  src/research/evidence/queries.py:46  `def _mean(xs: Iterable[float]) -> float | None:`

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


============================== PACKET B-0207 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0207 (tier B) - root research.evidence.mother_range_prior:main
- Intended behaviour (spec):
  [research.mc_kit] (authority: src/research/mc_kit/stats.py module docstring)
  - trade_stats returns {n, gross_mean, net_mean, win_rate, pf} from y_R_gross / y_R_net rows and replaces byte-identical copies in the sujan_crt and mother_range drivers.
  - arm_cells replaces computationally identical agree/disagree cell bodies (same four statistics per side, same null/zero handling), proven equal by a parity floor.
  - sign() is the shared >/</0/None classifier used by the asymmetry, magnitude and mother_range contracts.
  [research.evidence.mother_range_prior] (authority: src/research/evidence/mother_range_prior.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - MC-MRPRIOR-XAUUSD-M15-V1 — sparse mother-range inside signal x FM-054 trend prior.
  - Object frozen in docs/research/mother_range_prior_object.md. Do not retune PRIMARY after seeing y. P-EVID-01: the sparse independent SIGNAL is the causal SEM-026 mother inside-close entry set (not every-bar x side, the F-092/F-093 grain that collapsed); the prior is the SEM-028 agree rule. Not SEM-026 trade ledger (no walk, no SL/TP).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> run -> load_bars -> load_bars -> as_corpus -> measure -> unit_rows -> _ts
- Called from: research.ic002_entry_evolution.build_trajectories:_load_ohlcv_df, research.ic002_entry_evolution.build_trajectories:build_all, research.mother_range.driver:load_bars, research.probes.corpus:load_corpus, research.sujan_crt.driver:load_bars
KNOWN (already recorded - do NOT re-report these):
- F-094: Sparse mother-range inside signal plus trend prior (SEM-030) is underpowered on holdout; the honest result is INSUFFICIENT, not a retune

CODE (only these functions are under review; STUBS are context only)
### research.evidence.mother_range_prior:main  (src/research/evidence/mother_range_prior.py:224-237)
  224| def main() -> int:
  225|     import argparse
  226|     p = argparse.ArgumentParser(description="MC-MRPRIOR-XAUUSD-M15-V1 single-pass holdout")
  227|     p.add_argument("--out", default=str(OUT_DEFAULT))
  228|     args = p.parse_args()
  229|     report = run(Path(args.out))
  230|     print(
  231|         f"arm_s={report['arm_s']['verdict']} "
  232|         f"arm_t={report['arm_t']['verdict']} "
  233|         f"holdout_s_contrast={report['arm_s']['holdout']['contrast']} "
  234|         f"holdout_t_contrast={report['arm_t']['holdout']['contrast']} "
  235|         f"n_entries={report['n_entries']}"
  236|     )
  237|     return 0

### research.evidence.mother_range_prior:run  (src/research/evidence/mother_range_prior.py:199-221)
  199| def run(out_dir: Path | None = None) -> dict[str, Any]:
  200|     out_dir = out_dir or OUT_DEFAULT
  201|     corpus = contract_corpus()   # CH-corpus-ssot: the SSOT corpus
  202|     cols = _load_cols(SURFACES["clean_labels"], None)
  203|     bars = load_bars(corpus)
  204|     report = measure(cols, bars, corpus.calendar)
  205|     rows = unit_rows(cols, bars, corpus.calendar)
  206|     out_dir.mkdir(parents=True, exist_ok=True)
  207|     fp = fingerprint(rows, corpus)
  208|     (out_dir / "population_fingerprint.json").write_text(
  209|         json.dumps(fp, indent=2), encoding="utf-8"
  210|     )
  211|     (out_dir / "split_manifest.json").write_text(
  212|         json.dumps(report["split"], indent=2), encoding="utf-8"
  213|     )
  214|     (out_dir / "metrics.json").write_text(
  215|         json.dumps(report, indent=2, default=str), encoding="utf-8"
  216|     )
  217|     # mt00/mt01/run_manifest: measured, not asserted. See research/evidence/provenance.py for why
  218|     # the previous hardcoded {"status": "UNRUN"} write was a silent gap rather than an honest one.
  219|     report["provenance"] = finalize_run(CONTRACT_ID, out_dir)
  220|     report["fingerprint_sha256"] = fp["sha256"]
  221|     return report

### research.mc_kit.bars:load_bars  (src/research/mc_kit/bars.py:39-75)
   39| def load_bars(
   40|     source: "AdmittedCorpus | Path",
   41|     bar_cls: Type[BarT],
   42|     *,
   43|     parse_ts: Callable[[str], datetime] = parse_ts_iso19,
   44|     volume: Literal["required", "zero_default"] = "required",
   45| ) -> list[BarT]:
   46|     """Turn the authoritative corpus into `[bar_cls(...), ...]`, index-stamped.
   47| 
   48|     CH-corpus-ssot (2026-10-08): rows come from `data_ingestion.corpus_store.load` (the corpus
   49|     SSOT) — pass the `AdmittedCorpus` the driver already holds; a path is resolved through the
   50|     same SSOT. This helper never opens the CSV itself.
   51| 
   52|     `volume="required"` raises `KeyError` on a missing column (matches `mother_range.driver` /
   53|     `evidence.mother_range_prior`); `"zero_default"` falls back to `0.0` (matches
   54|     `sujan_crt.driver`, whose corpus's volume column is not load-bearing for that contract).
   55|     `bar_cls` is called positionally-by-keyword with exactly the 7 fields every target `Bar`
   56|     dataclass declares (`timestamp, open, high, low, close, volume, index`).
   57|     """
   58|     rows = as_corpus(source).records()
   59|     bars: list[BarT] = []
   60|     for i, row in enumerate(rows):
   61|         # Exact per-mode behavior, not a merged approximation: "required" raises KeyError on a
   62|         # missing column and ValueError on an empty one (matches row["volume"] in the originals);
   63|         # "zero_default" only falls back on a missing/empty/falsy value (matches sujan_crt's
   64|         # `row.get("volume") or 0.0`).
   65|         vol = float(row["volume"]) if volume == "required" else float(row.get("volume") or 0.0)
   66|         bars.append(bar_cls(
   67|             timestamp=parse_ts(row["timestamp"]),
   68|             open=float(row["open"]),
   69|             high=float(row["high"]),
   70|             low=float(row["low"]),
   71|             close=float(row["close"]),
   72|             volume=vol,
   73|             index=i,
   74|         ))
   75|     return bars

### research.mc_kit.bars:as_corpus  (src/research/mc_kit/bars.py:21-26)
   21| def as_corpus(source: "AdmittedCorpus | Path | str", instrument: str = "") -> AdmittedCorpus:
   22|     """The SSOT corpus for `source`: an AdmittedCorpus passes through; a path resolves via
   23|     `corpus_store.load` (identity + sequence check, process-cached -> same object)."""
   24|     if isinstance(source, AdmittedCorpus):
   25|         return source
   26|     return _ssot_load(source, instrument)

### research.evidence.mother_range_prior:measure  (src/research/evidence/mother_range_prior.py:153-196)
  153| def measure(cols: dict[str, list], bars: list[Any], calendar=None) -> dict[str, Any]:
  154|     rows = unit_rows(cols, bars, calendar)
  155|     train, hold, split = split_rows(rows)
  156|     tr_s = _arm_cells(train, "y_mfe_r")
  157|     ho_s = _arm_cells(hold, "y_mfe_r")
  158|     tr_t = _arm_cells(train, "y_time_to_mfe")
  159|     ho_t = _arm_cells(hold, "y_time_to_mfe")
  160|     return {
  161|         "contract_id": CONTRACT_ID,
  162|         "sem_id": SEM_ID,
  163|         "authority": "RESEARCH_ONLY",
  164|         "economic_claims_allowed": False,
  165|         "p_goal_04_opened": False,
  166|         "side_picker": False,
  167|         "sem028_primary_not_retuned": True,
  168|         "arm_s": {
  169|             "y": "y_mfe_r",
  170|             "train": tr_s,
  171|             "holdout": ho_s,
  172|             "sign_match": _sign(tr_s["contrast"]) == _sign(ho_s["contrast"]),
  173|             "verdict": verdict(tr_s, ho_s),
  174|         },
  175|         "arm_t": {
  176|             "y": "y_time_to_mfe",
  177|             "train": tr_t,
  178|             "holdout": ho_t,
  179|             "sign_match": _sign(tr_t["contrast"]) == _sign(ho_t["contrast"]),
  180|             "verdict": verdict(tr_t, ho_t),
  181|         },
  182|         "n_entries": len(rows),
  183|         "split": split,
  184|         "not": [
  185|             "trade PnL",
  186|             "G001",
  187|             "P-GOAL-04",
  188|             "SEM-026 ledger SL/TP walk",
  189|             "SEM-029 y_R_net overlay",
  190|             "SEM-028 every-bar agree",
  191|             "side picker",
  192|             "F-086 stride holdout",
  193|             "session/hour PRIMARY",
  194|             "xauusd_identity_l5",
  195|         ],
  196|     }

### research.evidence.mother_range_prior:unit_rows  (src/research/evidence/mother_range_prior.py:52-97)
   52| def unit_rows(cols: dict[str, list], bars: list[Any], calendar=None) -> list[dict[str, Any]]:
   53|     ts_col = _col(cols, "decision_ts", "timestamp") or []
   54|     side_col = [str(s or "").lower() for s in (_col(cols, "side", "direction") or [])]
   55|     mfe = _as_float_y(_col(cols, "y_mfe_r", "path_mfe_r") or [])
   56|     ttm = _as_float_y(_col(cols, "y_time_to_mfe") or [])
   57|     tb_raw = _col(cols, "features.trend_bias") or []
   58|     inst = _col(cols, "instrument") or []
   59| 
   60|     if not ts_col:
   61|         return []
   62| 
   63|     n = len(ts_col)
   64|     lookup: dict[tuple[str, str], dict[str, Any]] = {}
   65|     for i in range(n):
   66|         key = (_ts(ts_col[i]), side_col[i] if i < len(side_col) else "")
   67|         if key[1] == "":
   68|             continue
   69|         lookup[key] = {
   70|             "y_mfe_r": mfe[i] if i < len(mfe) else None,
   71|             "y_time_to_mfe": ttm[i] if i < len(ttm) else None,
   72|             "trend_bias": _tb_sign(tb_raw[i] if i < len(tb_raw) else None),
   73|             "instrument": str(inst[i] if i < len(inst) else "XAUUSD"),
   74|             "decision_ts": str(ts_col[i]),
   75|         }
   76| 
   77|     detected = detect_inside_close_entries(bars, calendar=calendar)
   78|     rows: list[dict[str, Any]] = []
   79|     for ev in detected:
   80|         key = (_ts(ev.timestamp), str(ev.direction).lower())
   81|         row = lookup.get(key)
   82|         if row is None:
   83|             continue
   84|         agree = _agree(str(ev.direction).lower(), row["trend_bias"])
   85|         rows.append({
   86|             "decision_ts": _ts(ev.timestamp),
   87|             "ts": ev.timestamp,
   88|             "entry_index": ev.entry_index,
   89|             "instrument": row["instrument"],
   90|             "side": str(ev.direction).lower(),
   91|             "trend_bias": row["trend_bias"],
   92|             "agree": agree,
   93|             "y_mfe_r": row["y_mfe_r"],
   94|             "y_time_to_mfe": row["y_time_to_mfe"],
   95|         })
   96|     rows.sort(key=lambda r: (r["ts"], r["side"]))
   97|     return rows

### research.evidence.mother_range_prior:_ts  (src/research/evidence/mother_range_prior.py:43-49)
   43| def _ts(ts: Any) -> str:
   44|     """Normalize a decision/entry timestamp to 'YYYY-MM-DD HH:MM:SS'."""
   45|     if isinstance(ts, str):
   46|         return _parse_ts(ts).strftime("%Y-%m-%d %H:%M:%S")
   47|     if isinstance(ts, datetime):
   48|         return ts.strftime("%Y-%m-%d %H:%M:%S")
   49|     return str(ts)
STUBS (callees outside this flow - signature + first docstring line only)
- research.evidence.asymmetry_contract:contract_corpus  src/research/evidence/asymmetry_contract.py:28  `def contract_corpus() -> AdmittedCorpus:`  - The contract's corpus, from the SSOT (CH-corpus-ssot 2026-10-08). Replaces the former
- research.evidence.driver:_load_cols  src/research/evidence/driver.py:78  `def _load_cols(surf: Surface, max_rows: int | None) -> dict[str, list]:`
- research.evidence.mother_range_prior:fingerprint  src/research/evidence/mother_range_prior.py:132  `def fingerprint(rows: list[dict], corpus) -> dict[str, Any]:`
- research.evidence.run_close_out:finalize_run  src/research/evidence/run_close_out.py:77  `def finalize_run(contract_id: str, out_dir: Path, *,`  - Write mt00 (measured), mt01 (honestly unrun), and a run manifest. Returns a summary.
- data_ingestion.corpus_store:load  src/data_ingestion/corpus_store.py:707  `def load(`  - Return THE authoritative corpus for `path` (see the block comment above).
- research.evidence.mother_range_prior:split_rows  src/research/evidence/mother_range_prior.py:100  `def split_rows(rows: list[dict[str, Any]]) -> tuple[list[dict], list[dict], dict]:`
- research.mc_kit.stats:arm_cells  src/research/mc_kit/stats.py:57  `def arm_cells(rows: list[dict[str, Any]], y_key: str) -> dict[str, Any]:`  - Split `rows` by their `"agree"` field into agree/disagree cells over `row[y_key]`.
- research.evidence.magnitude_prior:_sign  src/research/evidence/magnitude_prior.py:168  `def _sign(x: float | None) -> int | None:`
- research.evidence.mother_range_prior:verdict  src/research/evidence/mother_range_prior.py:122  `def verdict(train_c: dict, hold_c: dict) -> str:`
- research.evidence.queries:_col  src/research/evidence/queries.py:64  `def _col(cols: dict[str, list], *names: str) -> list | None:`
- research.evidence.queries:_as_float_y  src/research/evidence/queries.py:78  `def _as_float_y(y: Sequence[Any]) -> list[float | None]:`
- research.evidence.magnitude_prior:_tb_sign  src/research/evidence/magnitude_prior.py:34  `def _tb_sign(raw: Any) -> int | None:`
TRIVIAL (omitted, <= 4 lines): load_bars

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.records[7], parse_ts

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

