
============================== PACKET B-0241#1/2 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0241#1/2 (tier B) - root research.ic003b_sequence_geometry.build_all:build_all
- Intended behaviour (spec):
  [research.ic003b_sequence_geometry.build_all] (authority: src/research/ic003b_sequence_geometry/build_all.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Orchestrate IC-003B arms S / T / C and write artifacts.
  - Supports safe pause/resume via on-disk per-arm checkpoints under out_dir: arm_{S|T}_N{N}/shapes.json (+ assignment.jsonl) arm_C_N{N}.json checkpoint.json - machine-readable resume state RUN_STATUS.md - human pause/complete note
  - Incomplete in-memory work is discarded on kill; only written artifacts survive.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): build_all -> _planned_units -> _write_checkpoint -> _utc_now -> _write_run_status_md -> _c_complete -> _c_path -> _arm_complete
- Called from: research.ic003b_sequence_geometry.build_all:_load_arm, research.ic003b_sequence_geometry.build_all:_load_c, research.ic003b_sequence_geometry.build_all:inventory_units, research.ic003b_sequence_geometry.build_all:write_paused_checkpoint, scripts.research.ic003b_build:main

CODE (only these functions are under review; STUBS are context only)
### research.ic003b_sequence_geometry.build_all:build_all  (src/research/ic003b_sequence_geometry/build_all.py:309-672)  [WINDOW 309-658 of a 364-line function: names defined above line 309 are out of view - list them under Need to see, do not guess]
  309| def build_all(
  310|     *,
  311|     ic002_dir: Path | None = None,
  312|     out_dir: Path | None = None,
  313|     primary_N: tuple[int, ...] = PRIMARY_N,
  314|     diagnostic_N: tuple[int, ...] = DIAGNOSTIC_N,
  315|     resume: bool = True,
  316| ) -> dict[str, Any]:
  317|     ic002_dir = ic002_dir or DEFAULT_IC002
  318|     out_dir = out_dir or DEFAULT_OUT
  319|     out_dir.mkdir(parents=True, exist_ok=True)
  320| 
  321|     arm_s: dict[str, Any] = {}
  322|     arm_t: dict[str, Any] = {}
  323|     continuum_by_n: dict[str, Any] = {}
  324| 
  325|     planned = _planned_units(primary_N, diagnostic_N)
  326|     completed_units: list[str] = []
  327|     pending_units = list(planned)
  328| 
  329|     def _mark_done(unit: str) -> None:
  330|         if unit not in completed_units:
  331|             completed_units.append(unit)
  332|         if unit in pending_units:
  333|             pending_units.remove(unit)
  334|         _write_checkpoint(
  335|             out_dir,
  336|             status="RUNNING",
  337|             completed=list(completed_units),
  338|             pending=list(pending_units),
  339|             note=f"Last finished unit: {unit}",
  340|         )
  341|         _write_run_status_md(
  342|             out_dir,
  343|             status="RUNNING",
  344|             completed=list(completed_units),
  345|             pending=list(pending_units),
  346|             note=f"Last finished unit: {unit}",
  347|         )
  348| 
  349|     # Seed resume inventory
  350|     if resume:
  351|         for unit in planned:
  352|             if unit.startswith("C_"):
  353|                 N = int(unit.split("_N")[1])
  354|                 if _c_complete(out_dir, N):
  355|                     completed_units.append(unit)
  356|                     pending_units.remove(unit)
  357|             else:
  358|                 arm, npart = unit.split("_N")
  359|                 N = int(npart)
  360|                 if _arm_complete(out_dir, arm, N):
  361|                     completed_units.append(unit)
  362|                     pending_units.remove(unit)
  363|         logger.info(
  364|             "resume=%s completed=%s pending=%s",
  365|             resume,
  366|             completed_units,
  367|             pending_units,
  368|         )
  369|         _write_checkpoint(
  370|             out_dir,
  371|             status="RUNNING",
  372|             completed=list(completed_units),
  373|             pending=list(pending_units),
  374|             note="Resume build started",
  375|         )
  376| 
  377|     for role, n_list in (("primary", primary_N), ("diagnostic", diagnostic_N)):
  378|         for N in n_list:
  379|             need_s = not (resume and _arm_complete(out_dir, "S", N))
  380|             need_t = not (resume and _arm_complete(out_dir, "T", N))
  381|             need_c = not (resume and _c_complete(out_dir, N))
  382| 
  383|             if not need_s:
  384|                 logger.info("SKIP Arm S N=%s (checkpoint)", N)
  385|                 arm_s[str(N)] = _load_arm(out_dir, "S", N) or {}
  386|             if not need_t:
  387|                 logger.info("SKIP Arm T N=%s (checkpoint)", N)
  388|                 arm_t[str(N)] = _load_arm(out_dir, "T", N) or {}
  389|             if not need_c:
  390|                 logger.info("SKIP Arm C N=%s (checkpoint)", N)
  391|                 continuum_by_n[str(N)] = _load_c(out_dir, N) or {}
  392| 
  393|             if not (need_s or need_t or need_c):
  394|                 continue
  395| 
  396|             logger.info("load N=%s role=%s", N, role)
  397|             batch = load_batch(ic002_dir, N)
  398|             Z = np.asarray(batch.Z, dtype=np.float64)
  399|             fids = batch.feature_ids or TRAJECTORY_FEATURE_IDS
  400| 
  401|             Xs = path_summary_matrix(Z)
  402|             Xf = mflat(Z)
  403| 
  404|             if need_s:
  405|                 logger.info("Arm S N=%s", N)
  406|                 s_res = run_arm_s(
  407|                     Xs,
  408|                     batch.timestamps,
  409|                     batch.entry_indices,
  410|                     batch.trade_ids,
  411|                     batch.outcomes,
  412|                     N,
  413|                     role=role,
  414|                 )
  415|                 arm_s[str(N)] = s_res
  416|                 _write_arm_artifacts(
  417|                     out_dir, "S", N, s_res, batch.trade_ids, batch.outcomes
  418|                 )
  419|                 _mark_done(f"S_N{N}")
  420|             else:
  421|                 arm_s[str(N)] = _load_arm(out_dir, "S", N) or arm_s.get(str(N)) or {}
  422| 
  423|             if need_t:
  424|                 logger.info("Arm T N=%s (DTW)", N)
  425|                 ch = _channel_indices(fids)
  426|                 seqs = Z[:, :, ch]
  427|                 t_res = run_arm_t(
  428|                     seqs,
  429|                     batch.timestamps,
  430|                     batch.entry_indices,
  431|                     batch.trade_ids,
  432|                     batch.outcomes,
  433|                     N,
  434|                     role=role,
  435|                 )
  436|                 arm_t[str(N)] = t_res
  437|                 _write_arm_artifacts(
  438|                     out_dir, "T", N, t_res, batch.trade_ids, batch.outcomes
  439|                 )
  440|                 _mark_done(f"T_N{N}")
  441|             else:
  442|                 arm_t[str(N)] = _load_arm(out_dir, "T", N) or arm_t.get(str(N)) or {}
  443| 
  444|             if need_c:
  445|                 logger.info("Arm C N=%s", N)
  446|                 order = sorted(
  447|                     range(len(batch.entry_indices)),
  448|                     key=lambda i: (batch.timestamps[i] or "", batch.entry_indices[i]),
  449|                 )
  450|                 cut = int(round(len(order) * 0.7))
  451|                 is_idx = order[:cut]
  452|                 c_res = run_arm_c(Xf[is_idx], Xs[is_idx])
  453|                 continuum_by_n[str(N)] = c_res
  454|                 _c_path(out_dir, N).write_text(
  455|                     json.dumps(c_res, indent=2, sort_keys=True, default=str),
  456|                     encoding="utf-8",
  457|                 )
  458|                 _mark_done(f"C_N{N}")
  459|             else:
  460|                 continuum_by_n[str(N)] = (
  461|                     _load_c(out_dir, N) or continuum_by_n.get(str(N)) or {}
  462|                 )
  463| 
  464|     # Ensure all results loaded for rollup even if fully skipped path
  465|     for N in list(primary_N) + list(diagnostic_N):
  466|         if str(N) not in arm_s:
  467|             arm_s[str(N)] = _load_arm(out_dir, "S", N) or {}
  468|         if str(N) not in arm_t:
  469|             arm_t[str(N)] = _load_arm(out_dir, "T", N) or {}
  470|         if str(N) not in continuum_by_n:
  471|             continuum_by_n[str(N)] = _load_c(out_dir, N) or {}
  472| 
  473|     # program verdict
  474|     def _ok(arm: dict, N: int) -> bool:
  475|         v = (arm.get(str(N)) or {}).get("verdict", "")
  476|         return v == "LIBRARY_OK" or v == "LIBRARY_OK_DIAGNOSTIC"
  477| 
  478|     s_both = all(_ok(arm_s, N) for N in primary_N)
  479|     s_one = any(_ok(arm_s, N) for N in primary_N) and not s_both
  480|     t_both = all(_ok(arm_t, N) for N in primary_N)
  481| 
  482|     if s_both:
  483|         prog = "IC003B_LIBRARY_OK"
  484|         rec = "Arm S multi-N library OK under G1=0.85; research only; no production filters."
  485|     elif s_one or t_both:
  486|         prog = "IC003B_PARTIAL"
  487|         rec = (
  488|             "Partial library success (Arm S one N and/or Arm T multi-N). "
  489|             "Descriptive prototypes only; no production."
  490|         )
  491|     else:
  492|         prog = "IC003B_FAIL"
  493|         rec = (
  494|             "Neither Arm S multi-N nor Arm T multi-N passed library gates. "
  495|             "Accept representation-level boundary; do not loosen G1."
  496|         )
  497| 
  498|     cont_flags = set()
  499|     for N in primary_N:
  500|         c = continuum_by_n.get(str(N)) or {}
  501|         for fl in c.get("flags") or []:
  502|             cont_flags.add(fl)
  503| 
  504|     program_verdict = {
  505|         "label": prog,
  506|         "recommendation": rec,
  507|         "arm_S_primary": {str(N): arm_s.get(str(N), {}).get("verdict") for N in primary_N},
  508|         "arm_T_primary": {str(N): arm_t.get(str(N), {}).get("verdict") for N in primary_N},
  509|         "continuum_flags": sorted(cont_flags),
  510|     }
  511| 
  512|     report = {
  513|         "program": "H-IC003B-001",
  514|         "status": "RUN_COMPLETE",
  515|         "authority": "research_only",
  516|         "hard_flags": {
  517|             "IC003_GATE_AMENDMENT": False,
  518|             "ENTRY_TIME_SHAPE_FILTERS": False,
  519|             "NEW_ENGINES": False,
  520|         },
  521|         "arm_S": {k: {kk: vv for kk, vv in v.items() if kk != "labels"} for k, v in arm_s.items()},
  522|         "arm_T": {k: {kk: vv for kk, vv in v.items() if kk != "labels"} for k, v in arm_t.items()},
  523|         "arm_C": continuum_by_n,
  524|         "program_verdict": program_verdict,
  525|         "production_config_changed": False,
  526|     }
  527| 
  528|     (out_dir / "report.json").write_text(
  529|         json.dumps(report, indent=2, sort_keys=True, default=str), encoding="utf-8"
  530|     )
  531|     (out_dir / "arm_C_continuum.json").write_text(
  532|         json.dumps(continuum_by_n, indent=2, sort_keys=True), encoding="utf-8"
  533|     )
  534| 
  535|     lib_lines = [
  536|         "# IC-003B Shape Library",
  537|         "",
  538|         "> RESEARCH_ONLY | sequence geometry | **not** IC-003 gate amendment",
  539|         f"> Program: **{prog}**",
  540|         "",
  541|         rec,
  542|         "",
  543|     ]
  544|     for arm_name, arm in (("S", arm_s), ("T", arm_t)):
  545|         lib_lines.append(f"## Arm {arm_name}")
  546|         lib_lines.append("")
  547|         for N in list(primary_N) + list(diagnostic_N):
  548|             r = arm.get(str(N))
  549|             if not r:
  550|                 continue
  551|             lib_lines.append(
  552|                 f"### N={N} ({r.get('role')}) - **{r.get('verdict')}** k*={r.get('k_star')}"
  553|             )
  554|             lib_lines.append("")
  555|             g = r.get("gates") or {}
  556|             lib_lines.append(f"gates: `{json.dumps(g)}`")
  557|             lib_lines.append("")
  558|             if "LIBRARY_OK" not in str(r.get("verdict")):
  559|                 lib_lines.append("_No shapes promoted to library (failed gates)._")
  560|                 lib_lines.append("")
  561|                 continue
  562|             lib_lines.append("| shape_id | n_is | n_oos | tp_oos | medoid |")
  563|             lib_lines.append("|----------|-----:|------:|-------:|--------|")
  564|             for s in r.get("shapes") or []:
  565|                 lib_lines.append(
  566|                     f"| `{s['shape_id']}` | {s.get('n_is')} | {s.get('n_oos')} | "
  567|                     f"{s.get('tp_rate_oos')} | `{s.get('medoid_trade_id')}` |"
  568|                 )
  569|             lib_lines.append("")
  570|     (out_dir / "SHAPE_LIBRARY.md").write_text("\n".join(lib_lines) + "\n", encoding="utf-8")
  571| 
  572|     lines = [
  573|         "# H-IC003B-001 - Sequence Geometry Report",
  574|         "",
  575|         "> RESEARCH_ONLY | **not** an IC-003 G1 amendment | G1 stays **0.85** for Arm S",
  576|         "",
  577|         f"**Program verdict:** **{prog}**",
  578|         "",
  579|         rec,
  580|         "",
  581|         "## Arm S (path summary, primary)",
  582|         "",
  583|         "| N | role | k* | verdict | G1 sse | G2 sil | G3 | G4 |",
  584|         "|---:|------|---:|---------|-------:|-------:|----|----|",
  585|     ]
  586|     for N in list(primary_N) + list(diagnostic_N):
  587|         r = arm_s.get(str(N)) or {}
  588|         g = r.get("gates") or {}
  589|         lines.append(
  590|             f"| {N} | {r.get('role')} | {r.get('k_star')} | **{r.get('verdict')}** | "
  591|             f"{g.get('G1', {}).get('sse_ratio')} | {g.get('G2', {}).get('silhouette')} | "
  592|             f"{g.get('G3', {}).get('ok')} | {g.get('G4', {}).get('ok')} |"
  593|         )
  594|     lines += [
  595|         "",
  596|         "## Arm T (DTW medoids, secondary)",
  597|         "",
  598|         "| N | role | k* | verdict | G1_T ratio | G2_T sil | G3 | G4 |",
  599|         "|---:|------|---:|---------|-----------:|---------:|----|----|",
  600|     ]
  601|     for N in list(primary_N) + list(diagnostic_N):
  602|         r = arm_t.get(str(N)) or {}
  603|         g = r.get("gates") or {}
  604|         lines.append(
  605|             f"| {N} | {r.get('role')} | {r.get('k_star')} | **{r.get('verdict')}** | "
  606|             f"{g.get('G1_T', {}).get('ratio')} | {g.get('G2_T', {}).get('silhouette')} | "
  607|             f"{g.get('G3_T', {}).get('ok')} | {g.get('G4', {}).get('ok')} |"
  608|         )
  609|     lines += [
  610|         "",
  611|         "## Arm C (continuum diagnostic)",
  612|         "",
  613|         f"Flags (union over primary N): **{program_verdict['continuum_flags']}**",
  614|         "",
  615|     ]
  616|     for N in primary_N:
  617|         c = continuum_by_n.get(str(N)) or {}
  618|         lines.append(f"### N={N}")
  619|         lines.append(f"- flags: {c.get('flags')}")
  620|         for name, rr in (c.get("reprs") or {}).items():
  621|             lines.append(
  622|                 f"- {name}: cumvar_4={rr.get('cumvar_4')} max_sil={rr.get('max_kmeans_silhouette_on_pcs')}"
  623|             )
  624|         lines.append("")
  625|     lines += [
  626|         "## Epistemic note",
  627|         "",
  628|         "- IC-003 archive (M-FLAT) remains LIBRARY_FAIL under G1=0.85.",
  629|         "- IC-003B tests **representation change**, not gate looseness.",
  630|         "- LIBRARY_OK still ≠ entry-time filters or expectancy authority.",
  631|         "- IC-002 path information is independent of prototype compressibility.",
  632|         "",
  633|         "## Explicit non-actions",
  634|         "- No production config / shape_id filters / engines",
  635|         "",
  636|     ]
  637|     (out_dir / "REPORT.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
  638| 
  639|     pins = {}
  640|     for N in list(primary_N) + list(diagnostic_N):
  641|         npz = ic002_dir / f"trajectories_N{N}.npz"
  642|         if npz.exists():
  643|             pins[f"N{N}"] = sha256_file(npz)
  644|     (out_dir / "manifest.json").write_text(
  645|         json.dumps(
  646|             {
  647|                 "program": "H-IC003B-001",
  648|                 "ic002_pins": pins,
  649|                 "program_verdict": program_verdict,
  650|             },
  651|             indent=2,
  652|             sort_keys=True,
  653|         ),
  654|         encoding="utf-8",
  655|     )
  656| 
  657|     _write_checkpoint(
  658|         out_dir,
STUBS (callees outside this flow - signature + first docstring line only)
- research.ic003b_sequence_geometry.build_all:_load_arm  src/research/ic003b_sequence_geometry/build_all.py:76  `def _load_arm(out_dir: Path, arm: str, N: int) -> dict[str, Any] | None:`
- research.ic003b_sequence_geometry.build_all:_load_c  src/research/ic003b_sequence_geometry/build_all.py:101  `def _load_c(out_dir: Path, N: int) -> dict[str, Any] | None:`
- research.ic002_entry_evolution.io_util:load_batch  src/research/ic002_entry_evolution/io_util.py:115  `def load_batch(out_dir: Path, N: int) -> TrajectoryBatch:`
- research.ic003b_sequence_geometry.summarize:path_summary_matrix  src/research/ic003b_sequence_geometry/summarize.py:9  `def path_summary_matrix(Z: np.ndarray) -> np.ndarray:`  - Z: (n, N, D) path-relative trajectories.
- research.ic003b_sequence_geometry.summarize:mflat  src/research/ic003b_sequence_geometry/summarize.py:33  `def mflat(Z: np.ndarray) -> np.ndarray:`
- research.ic003b_sequence_geometry.cluster_euclid:run_arm_s  src/research/ic003b_sequence_geometry/cluster_euclid.py:86  `def run_arm_s(`
- research.ic003b_sequence_geometry.build_all:_write_arm_artifacts  src/research/ic003b_sequence_geometry/build_all.py:107  `def _write_arm_artifacts(`
- research.ic003b_sequence_geometry.build_all:_channel_indices  src/research/ic003b_sequence_geometry/build_all.py:42  `def _channel_indices(feature_ids: tuple[str, ...] | list[str]) -> list[int]:`
- research.ic003b_sequence_geometry.cluster_dtw:run_arm_t  src/research/ic003b_sequence_geometry/cluster_dtw.py:79  `def run_arm_t(`  - seqs: (n, N, 3) path channels.
- research.ic003b_sequence_geometry.continuum:run_arm_c  src/research/ic003b_sequence_geometry/continuum.py:61  `def run_arm_c(X_flat: np.ndarray, X_sum: np.ndarray) -> dict[str, Any]:`
- research.ic002_entry_evolution.io_util:sha256_file  src/research/ic002_entry_evolution/io_util.py:50  `def sha256_file(path: Path) -> str:`
- research.ic003b_sequence_geometry.build_all:_arm_dir  src/research/ic003b_sequence_geometry/build_all.py:56  `def _arm_dir(out_dir: Path, arm: str, N: int) -> Path:`
TRIVIAL (omitted, <= 4 lines): _utc_now, _c_path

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


============================== PACKET B-0241#2/2 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0241#2/2 (tier B) - root research.ic003b_sequence_geometry.build_all:build_all
- Intended behaviour (spec):
  [research.ic003b_sequence_geometry.build_all] (authority: src/research/ic003b_sequence_geometry/build_all.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Orchestrate IC-003B arms S / T / C and write artifacts.
  - Supports safe pause/resume via on-disk per-arm checkpoints under out_dir: arm_{S|T}_N{N}/shapes.json (+ assignment.jsonl) arm_C_N{N}.json checkpoint.json - machine-readable resume state RUN_STATUS.md - human pause/complete note
  - Incomplete in-memory work is discarded on kill; only written artifacts survive.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): build_all -> _planned_units -> _write_checkpoint -> _utc_now -> _write_run_status_md -> _c_complete -> _c_path -> _arm_complete
- Called from: research.ic003b_sequence_geometry.build_all:_load_arm, research.ic003b_sequence_geometry.build_all:_load_c, research.ic003b_sequence_geometry.build_all:inventory_units, research.ic003b_sequence_geometry.build_all:write_paused_checkpoint, scripts.research.ic003b_build:main

CODE (only these functions are under review; STUBS are context only)
### research.ic003b_sequence_geometry.build_all:build_all  (src/research/ic003b_sequence_geometry/build_all.py:309-672)  [WINDOW 629-672 of a 364-line function: names defined above line 629 are out of view - list them under Need to see, do not guess]
  309| def build_all(
  310|     *,
  311|     ic002_dir: Path | None = None,
  312|     out_dir: Path | None = None,
  313|     primary_N: tuple[int, ...] = PRIMARY_N,
  314|     diagnostic_N: tuple[int, ...] = DIAGNOSTIC_N,
  315|     resume: bool = True,
  ...
  629|         "- IC-003B tests **representation change**, not gate looseness.",
  630|         "- LIBRARY_OK still ≠ entry-time filters or expectancy authority.",
  631|         "- IC-002 path information is independent of prototype compressibility.",
  632|         "",
  633|         "## Explicit non-actions",
  634|         "- No production config / shape_id filters / engines",
  635|         "",
  636|     ]
  637|     (out_dir / "REPORT.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
  638| 
  639|     pins = {}
  640|     for N in list(primary_N) + list(diagnostic_N):
  641|         npz = ic002_dir / f"trajectories_N{N}.npz"
  642|         if npz.exists():
  643|             pins[f"N{N}"] = sha256_file(npz)
  644|     (out_dir / "manifest.json").write_text(
  645|         json.dumps(
  646|             {
  647|                 "program": "H-IC003B-001",
  648|                 "ic002_pins": pins,
  649|                 "program_verdict": program_verdict,
  650|             },
  651|             indent=2,
  652|             sort_keys=True,
  653|         ),
  654|         encoding="utf-8",
  655|     )
  656| 
  657|     _write_checkpoint(
  658|         out_dir,
  659|         status="RUN_COMPLETE",
  660|         completed=list(planned),
  661|         pending=[],
  662|         note=f"Program verdict: {prog}",
  663|         extra={"program_verdict": program_verdict},
  664|     )
  665|     _write_run_status_md(
  666|         out_dir,
  667|         status="RUN_COMPLETE",
  668|         completed=list(planned),
  669|         pending=[],
  670|         note=f"Program verdict: {prog}",
  671|     )
  672|     return report
STUBS (callees outside this flow - signature + first docstring line only)
- research.ic003b_sequence_geometry.build_all:_load_arm  src/research/ic003b_sequence_geometry/build_all.py:76  `def _load_arm(out_dir: Path, arm: str, N: int) -> dict[str, Any] | None:`
- research.ic003b_sequence_geometry.build_all:_load_c  src/research/ic003b_sequence_geometry/build_all.py:101  `def _load_c(out_dir: Path, N: int) -> dict[str, Any] | None:`
- research.ic002_entry_evolution.io_util:load_batch  src/research/ic002_entry_evolution/io_util.py:115  `def load_batch(out_dir: Path, N: int) -> TrajectoryBatch:`
- research.ic003b_sequence_geometry.summarize:path_summary_matrix  src/research/ic003b_sequence_geometry/summarize.py:9  `def path_summary_matrix(Z: np.ndarray) -> np.ndarray:`  - Z: (n, N, D) path-relative trajectories.
- research.ic003b_sequence_geometry.summarize:mflat  src/research/ic003b_sequence_geometry/summarize.py:33  `def mflat(Z: np.ndarray) -> np.ndarray:`
- research.ic003b_sequence_geometry.cluster_euclid:run_arm_s  src/research/ic003b_sequence_geometry/cluster_euclid.py:86  `def run_arm_s(`
- research.ic003b_sequence_geometry.build_all:_write_arm_artifacts  src/research/ic003b_sequence_geometry/build_all.py:107  `def _write_arm_artifacts(`
- research.ic003b_sequence_geometry.build_all:_channel_indices  src/research/ic003b_sequence_geometry/build_all.py:42  `def _channel_indices(feature_ids: tuple[str, ...] | list[str]) -> list[int]:`
- research.ic003b_sequence_geometry.cluster_dtw:run_arm_t  src/research/ic003b_sequence_geometry/cluster_dtw.py:79  `def run_arm_t(`  - seqs: (n, N, 3) path channels.
- research.ic003b_sequence_geometry.continuum:run_arm_c  src/research/ic003b_sequence_geometry/continuum.py:61  `def run_arm_c(X_flat: np.ndarray, X_sum: np.ndarray) -> dict[str, Any]:`
- research.ic002_entry_evolution.io_util:sha256_file  src/research/ic002_entry_evolution/io_util.py:50  `def sha256_file(path: Path) -> str:`
- research.ic003b_sequence_geometry.build_all:_arm_dir  src/research/ic003b_sequence_geometry/build_all.py:56  `def _arm_dir(out_dir: Path, arm: str, N: int) -> Path:`
TRIVIAL (omitted, <= 4 lines): _utc_now, _c_path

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


============================== PACKET B-0242 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0242 (tier B) - root research.ic003b_sequence_geometry.build_all:build_all
- Intended behaviour (spec):
  [research.ic003b_sequence_geometry.build_all] (authority: src/research/ic003b_sequence_geometry/build_all.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Orchestrate IC-003B arms S / T / C and write artifacts.
  - Supports safe pause/resume via on-disk per-arm checkpoints under out_dir: arm_{S|T}_N{N}/shapes.json (+ assignment.jsonl) arm_C_N{N}.json checkpoint.json - machine-readable resume state RUN_STATUS.md - human pause/complete note
  - Incomplete in-memory work is discarded on kill; only written artifacts survive.
  [research.ic003b_sequence_geometry.cluster_dtw] (authority: src/research/ic003b_sequence_geometry/cluster_dtw.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Arm T: DTW + k-medoids on 3-channel paths.
  [research.ic003b_sequence_geometry.cluster_euclid] (authority: src/research/ic003b_sequence_geometry/cluster_euclid.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Arm S: Euclidean library on path-summary vectors (IC-003 v1 gates).
  [research.ic003b_sequence_geometry.dtw] (authority: src/research/ic003b_sequence_geometry/dtw.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Deterministic DTW with Sakoe-Chiba band (Arm T).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _sse -> _tp_rate [i] -> _outcome_mix [i] -> _write_arm_artifacts [i] -> _channel_indices [i] -> run_arm_t [i] -> _time_split -> sakoe_chiba_radius
- Called from: research.ic003b_sequence_geometry.build_all:build_all, research.ic003b_sequence_geometry.cluster_euclid:run_arm_s, research.ic003b_sequence_geometry.dtw:dtw_euclidean, research.ic003b_sequence_geometry.dtw:dtw_to_medoids, research.ic003b_sequence_geometry.dtw:pairwise_dtw

CODE (only these functions are under review; STUBS are context only)
### research.ic003b_sequence_geometry.cluster_euclid:_sse  (src/research/ic003b_sequence_geometry/cluster_euclid.py:43-48)
   43| def _sse(X: np.ndarray, labels: np.ndarray, centers: np.ndarray) -> float:
   44|     s = 0.0
   45|     for i in range(len(X)):
   46|         d = X[i] - centers[int(labels[i])]
   47|         s += float(np.dot(d, d))
   48|     return s

### research.ic003b_sequence_geometry.build_all:_write_arm_artifacts  (src/research/ic003b_sequence_geometry/build_all.py:107-134)
  107| def _write_arm_artifacts(
  108|     out_dir: Path,
  109|     arm_name: str,
  110|     N: int,
  111|     res: dict[str, Any],
  112|     trade_ids: list[str],
  113|     outcomes: list[str],
  114| ) -> None:
  115|     sub = _arm_dir(out_dir, arm_name, N)
  116|     sub.mkdir(parents=True, exist_ok=True)
  117|     slim = {k: v for k, v in res.items() if k != "labels"}
  118|     (sub / "shapes.json").write_text(
  119|         json.dumps(slim, indent=2, sort_keys=True, default=str),
  120|         encoding="utf-8",
  121|     )
  122|     if res.get("labels") is not None:
  123|         with open(sub / "assignment.jsonl", "w", encoding="utf-8") as f:
  124|             for i, lab in enumerate(res["labels"]):
  125|                 f.write(
  126|                     json.dumps(
  127|                         {
  128|                             "trade_id": trade_ids[i],
  129|                             "label": int(lab),
  130|                             "outcome": outcomes[i],
  131|                         }
  132|                     )
  133|                     + "\n"
  134|                 )

### research.ic003b_sequence_geometry.build_all:_channel_indices  (src/research/ic003b_sequence_geometry/build_all.py:42-49)
   42| def _channel_indices(feature_ids: tuple[str, ...] | list[str]) -> list[int]:
   43|     fids = list(feature_ids)
   44|     idx = []
   45|     for ch in DTW_CHANNELS:
   46|         if ch not in fids:
   47|             raise RuntimeError(f"DTW channel {ch} missing from feature_ids")
   48|         idx.append(fids.index(ch))
   49|     return idx

### research.ic003b_sequence_geometry.cluster_dtw:run_arm_t  (src/research/ic003b_sequence_geometry/cluster_dtw.py:79-236)
   79| def run_arm_t(
   80|     seqs: np.ndarray,
   81|     timestamps: list[str],
   82|     entry_indices: list[int],
   83|     trade_ids: list[str],
   84|     outcomes: list[str],
   85|     N: int,
   86|     *,
   87|     oos_split: float = 0.3,
   88|     role: str = "primary",
   89| ) -> dict[str, Any]:
   90|     """
   91|     seqs: (n, N, 3) path channels.
   92|     """
   93|     seqs = np.nan_to_num(np.asarray(seqs, dtype=np.float64), nan=0.0, posinf=0.0, neginf=0.0)
   94|     is_idx, oos_idx = _time_split(timestamps, entry_indices, oos_split)
   95|     if len(is_idx) < max(K_GRID) + 10:
   96|         return {"N": N, "arm": "T", "role": role, "verdict": "INSUFFICIENT"}
   97| 
   98|     radius = sakoe_chiba_radius(N)
   99|     rng = np.random.RandomState(SEED)
  100|     is_arr = np.array(is_idx, dtype=int)
  101|     if len(is_arr) > DTW_IS_SUBSAMPLE_MAX:
  102|         sub_local = rng.choice(len(is_arr), size=DTW_IS_SUBSAMPLE_MAX, replace=False)
  103|         sub_idx = is_arr[sub_local]
  104|     else:
  105|         sub_idx = is_arr
  106| 
  107|     seqs_sub = seqs[sub_idx]
  108|     D = pairwise_dtw(seqs_sub, radius=radius)
  109| 
  110|     # k selection on subsample distance matrix
  111|     best_k, best_sil = K_GRID[0], -1.0
  112|     sil_by_k: dict[int, float] = {}
  113|     for k in K_GRID:
  114|         if len(sub_idx) <= k:
  115|             continue
  116|         med = _pam(D, k)
  117|         labels = np.argmin(D[:, med], axis=1)
  118|         s = _silhouette_precomputed(D, labels)
  119|         sil_by_k[k] = s
  120|         if s > best_sil:
  121|             best_sil, best_k = s, k
  122| 
  123|     medoids_local = _pam(D, best_k)
  124|     medoid_global = sub_idx[medoids_local]
  125|     medoid_seqs = seqs[medoid_global]
  126| 
  127|     # assign all
  128|     labels_all, dist_all = dtw_to_medoids(seqs, medoid_seqs, radius=radius)
  129| 
  130|     # G1_T: within / pairwise mean on subsample
  131|     labels_sub = labels_all[sub_idx]
  132|     within = []
  133|     for ci in range(best_k):
  134|         members = np.where(labels_sub == ci)[0]
  135|         if len(members) == 0:
  136|             continue
  137|         mloc = int(np.where(medoids_local == medoids_local[ci])[0][0]) if False else ci
  138|         # distance of members to their medoid in D
  139|         # map: members are indices into sub; medoid local index
  140|         med_l = medoids_local[ci]
  141|         within.extend(D[members, med_l].tolist())
  142|     mean_within = float(np.mean(within)) if within else 1.0
  143|     # mean pairwise upper triangle of D
  144|     iu = np.triu_indices(len(sub_idx), k=1)
  145|     mean_pair = float(np.mean(D[iu])) if len(iu[0]) else 1.0
  146|     g1_ratio = mean_within / mean_pair if mean_pair > 0 else 1.0
  147|     g1_ok = g1_ratio <= G1_T_RATIO_MAX
  148| 
  149|     labels_sub_final = np.argmin(D[:, medoids_local], axis=1)
  150|     sil = _silhouette_precomputed(D, labels_sub_final)
  151|     g2_ok = sil >= G2_T_SILHOUETTE_MIN
  152| 
  153|     is_set, oos_set = set(is_idx), set(oos_idx)
  154|     shapes = []
  155|     g3_ok = True
  156|     g4_ok = True
  157|     purity = []
  158|     global_tp = sum(1 for o in outcomes if o == "TP_HIT") / max(len(outcomes), 1)
  159| 
  160|     for c in range(best_k):
  161|         members = [i for i in range(len(labels_all)) if int(labels_all[i]) == c]
  162|         mem_is = [i for i in members if i in is_set]
  163|         mem_oos = [i for i in members if i in oos_set]
  164|         if len(mem_is) < G4_MIN_N_IS or len(mem_oos) < G4_MIN_N_OOS:
  165|             g4_ok = False
  166| 
  167|         is_d = dist_all[mem_is] if mem_is else np.array([0.0])
  168|         oos_d = dist_all[mem_oos] if mem_oos else np.array([0.0])
  169|         mu = float(np.median(is_d))
  170|         mad = float(np.median(np.abs(is_d - mu))) if len(is_d) else 1.0
  171|         scale = max(float(np.std(is_d)) if len(is_d) > 1 else 0.0, 1.4826 * mad, 1e-3)
  172|         if mem_oos:
  173|             z = (float(np.median(oos_d)) - mu) / scale
  174|             if z > 2.0:
  175|                 g3_ok = False
  176|         else:
  177|             z = 0.0
  178| 
  179|         tp_oos = (
  180|             sum(1 for i in mem_oos if outcomes[i] == "TP_HIT") / len(mem_oos)
  181|             if mem_oos
  182|             else None
  183|         )
  184|         if (
  185|             tp_oos is not None
  186|             and len(mem_oos) >= 50
  187|             and abs(tp_oos - global_tp) * 100 >= 10
  188|         ):
  189|             purity.append(f"T_N{N}_k{best_k}_s{c:02d}: tp_oos={tp_oos:.3f}")
  190| 
  191|         shapes.append(
  192|             {
  193|                 "shape_id": f"T_N{N}_k{best_k}_s{c:02d}",
  194|                 "arm": "T",
  195|                 "N": N,
  196|                 "k": best_k,
  197|                 "cluster": c,
  198|                 "n_is": len(mem_is),
  199|                 "n_oos": len(mem_oos),
  200|                 "medoid_trade_id": trade_ids[int(medoid_global[c])],
  201|                 "outcome_mix_oos": dict(
  202|                     Counter(outcomes[i] for i in mem_oos)
  203|                 ),
  204|                 "tp_rate_oos": tp_oos,
  205|                 "g3_z": round(z, 4),
  206|             }
  207|         )
  208| 
  209|     geometry_ok = g1_ok and g2_ok and g3_ok and g4_ok
  210|     verdict = "LIBRARY_OK" if geometry_ok else "LIBRARY_FAIL"
  211|     if role == "diagnostic":
  212|         verdict = (
  213|             verdict + "_DIAGNOSTIC" if verdict != "INSUFFICIENT" else verdict
  214|         )
  215| 
  216|     return {
  217|         "N": N,
  218|         "arm": "T",
  219|         "role": role,
  220|         "k_star": best_k,
  221|         "silhouette_by_k": {str(k): round(v, 4) for k, v in sil_by_k.items()},
  222|         "n_subsample": int(len(sub_idx)),
  223|         "radius": radius,
  224|         "gates": {
  225|             "G1_T": {"ratio": round(g1_ratio, 4), "ok": g1_ok, "max": G1_T_RATIO_MAX},
  226|             "G2_T": {"silhouette": round(sil, 4), "ok": g2_ok, "min": G2_T_SILHOUETTE_MIN},
  227|             "G3_T": {"ok": g3_ok},
  228|             "G4": {"ok": g4_ok},
  229|             "G5": {"ok": True},
  230|         },
  231|         "verdict": verdict,
  232|         "purity_notes": purity,
  233|         "shapes": shapes,
  234|         "labels": labels_all.tolist(),
  235|         "medoid_indices": medoid_global.tolist(),
  236|     }

### research.ic003b_sequence_geometry.cluster_dtw:_time_split  (src/research/ic003b_sequence_geometry/cluster_dtw.py:26-32)
   26| def _time_split(timestamps: list[str], entry_indices: list[int], oos_split: float):
   27|     order = sorted(
   28|         range(len(entry_indices)),
   29|         key=lambda i: (timestamps[i] or "", entry_indices[i]),
   30|     )
   31|     cut = int(round(len(order) * (1.0 - oos_split)))
   32|     return order[:cut], order[cut:]
STUBS (callees outside this flow - signature + first docstring line only)
- research.ic003b_sequence_geometry.build_all:_arm_dir  src/research/ic003b_sequence_geometry/build_all.py:56  `def _arm_dir(out_dir: Path, arm: str, N: int) -> Path:`
- research.ic003b_sequence_geometry.dtw:pairwise_dtw  src/research/ic003b_sequence_geometry/dtw.py:38  `def pairwise_dtw(seqs: np.ndarray, radius: int | None = None) -> np.ndarray:`  - seqs: (n, N, C) → symmetric (n, n) distance matrix.
- research.ic003b_sequence_geometry.cluster_dtw:_pam  src/research/ic003b_sequence_geometry/cluster_dtw.py:35  `def _pam(D: np.ndarray, k: int, max_iter: int = 15) -> np.ndarray:`  - Simple PAM k-medoids; returns medoid indices into D.
- research.ic003b_sequence_geometry.cluster_dtw:_silhouette_precomputed  src/research/ic003b_sequence_geometry/cluster_dtw.py:71  `def _silhouette_precomputed(D: np.ndarray, labels: np.ndarray) -> float:`
- research.ic003b_sequence_geometry.dtw:dtw_to_medoids  src/research/ic003b_sequence_geometry/dtw.py:71  `def dtw_to_medoids(seqs: np.ndarray, medoid_seqs: np.ndarray, radius: int | None = None):`  - seqs: (n, N, C), medoid_seqs: (k, N, C)
TRIVIAL (omitted, <= 4 lines): _tp_rate, _outcome_mix, sakoe_chiba_radius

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


============================== PACKET B-0243 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0243 (tier B) - root research.ic003b_sequence_geometry.build_all:build_all
- Intended behaviour (spec):
  [research.ic003b_sequence_geometry.cluster_dtw] (authority: src/research/ic003b_sequence_geometry/cluster_dtw.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Arm T: DTW + k-medoids on 3-channel paths.
  [research.ic003b_sequence_geometry.continuum] (authority: src/research/ic003b_sequence_geometry/continuum.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Arm C: PCA continuum diagnostic.
  [research.ic003b_sequence_geometry.dtw] (authority: src/research/ic003b_sequence_geometry/dtw.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Deterministic DTW with Sakoe-Chiba band (Arm T).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): pairwise_dtw -> dtw_euclidean -> _pam [i] -> _silhouette_precomputed [i] -> dtw_to_medoids [i] -> run_arm_c [i] -> _pca_report
- Called from: research.ic003b_sequence_geometry.build_all:build_all, research.ic003b_sequence_geometry.cluster_dtw:run_arm_t

CODE (only these functions are under review; STUBS are context only)
### research.ic003b_sequence_geometry.dtw:pairwise_dtw  (src/research/ic003b_sequence_geometry/dtw.py:38-68)
   38| def pairwise_dtw(seqs: np.ndarray, radius: int | None = None) -> np.ndarray:
   39|     """seqs: (n, N, C) → symmetric (n, n) distance matrix.
   40| 
   41|     Parallelized over upper-triangle pairs for practical IC-003B runtimes.
   42|     """
   43|     n = seqs.shape[0]
   44|     D = np.zeros((n, n), dtype=np.float64)
   45|     if n == 0:
   46|         return D
   47|     if radius is None:
   48|         radius = sakoe_chiba_radius(seqs.shape[1])
   49|     pairs = [(i, j) for i in range(n) for j in range(i + 1, n)]
   50| 
   51|     def _one(pair):
   52|         i, j = pair
   53|         return i, j, dtw_euclidean(seqs[i], seqs[j], radius=radius)
   54| 
   55|     # Thread pool: release GIL on numpy inner loops somewhat; good enough for n<=3000
   56|     try:
   57|         from concurrent.futures import ThreadPoolExecutor
   58|         import os
   59| 
   60|         workers = min(8, max(2, (os.cpu_count() or 4)))
   61|         with ThreadPoolExecutor(max_workers=workers) as ex:
   62|             for i, j, d in ex.map(_one, pairs, chunksize=max(1, len(pairs) // (workers * 8))):
   63|                 D[i, j] = D[j, i] = d
   64|     except Exception:
   65|         for i, j in pairs:
   66|             d = dtw_euclidean(seqs[i], seqs[j], radius=radius)
   67|             D[i, j] = D[j, i] = d
   68|     return D

### research.ic003b_sequence_geometry.dtw:dtw_euclidean  (src/research/ic003b_sequence_geometry/dtw.py:13-35)
   13| def dtw_euclidean(a: np.ndarray, b: np.ndarray, radius: int | None = None) -> float:
   14|     """
   15|     a, b: (N, C) sequences.
   16|     Standard DTW with optional Sakoe-Chiba window.
   17|     """
   18|     a = np.asarray(a, dtype=np.float64)
   19|     b = np.asarray(b, dtype=np.float64)
   20|     n, c = a.shape
   21|     m = b.shape[0]
   22|     if radius is None:
   23|         radius = sakoe_chiba_radius(max(n, m))
   24|     # cost matrix with inf
   25|     INF = 1e18
   26|     D = np.full((n + 1, m + 1), INF, dtype=np.float64)
   27|     D[0, 0] = 0.0
   28|     for i in range(1, n + 1):
   29|         j0 = max(1, i - radius)
   30|         j1 = min(m, i + radius)
   31|         ai = a[i - 1]
   32|         for j in range(j0, j1 + 1):
   33|             cost = float(np.sum((ai - b[j - 1]) ** 2))
   34|             D[i, j] = cost + min(D[i - 1, j], D[i, j - 1], D[i - 1, j - 1])
   35|     return float(np.sqrt(D[n, m])) if np.isfinite(D[n, m]) else INF

### research.ic003b_sequence_geometry.cluster_dtw:_pam  (src/research/ic003b_sequence_geometry/cluster_dtw.py:35-68)
   35| def _pam(D: np.ndarray, k: int, max_iter: int = 15) -> np.ndarray:
   36|     """Simple PAM k-medoids; returns medoid indices into D."""
   37|     n = D.shape[0]
   38|     rng = np.random.RandomState(SEED)
   39|     medoids = np.sort(rng.choice(n, size=k, replace=False))
   40|     for _ in range(max_iter):
   41|         # assign
   42|         labels = np.argmin(D[:, medoids], axis=1)
   43|         new_medoids = medoids.copy()
   44|         improved = False
   45|         for ci, m in enumerate(medoids):
   46|             members = np.where(labels == ci)[0]
   47|             if len(members) == 0:
   48|                 continue
   49|             # pick member minimizing total distance to other members
   50|             best = m
   51|             best_cost = np.sum(D[m, members])
   52|             for cand in members:
   53|                 cost = np.sum(D[cand, members])
   54|                 if cost < best_cost - 1e-12:
   55|                     best_cost = cost
   56|                     best = cand
   57|                     improved = True
   58|             new_medoids[ci] = best
   59|         new_medoids = np.unique(new_medoids)
   60|         # refill if collapsed
   61|         while len(new_medoids) < k:
   62|             extra = rng.randint(0, n)
   63|             if extra not in new_medoids:
   64|                 new_medoids = np.sort(np.append(new_medoids, extra))
   65|         if not improved and np.array_equal(np.sort(new_medoids), np.sort(medoids)):
   66|             break
   67|         medoids = np.sort(new_medoids)
   68|     return medoids

### research.ic003b_sequence_geometry.cluster_dtw:_silhouette_precomputed  (src/research/ic003b_sequence_geometry/cluster_dtw.py:71-76)
   71| def _silhouette_precomputed(D: np.ndarray, labels: np.ndarray) -> float:
   72|     from sklearn.metrics import silhouette_score
   73| 
   74|     if len(set(labels.tolist())) < 2:
   75|         return -1.0
   76|     return float(silhouette_score(D, labels, metric="precomputed"))

### research.ic003b_sequence_geometry.dtw:dtw_to_medoids  (src/research/ic003b_sequence_geometry/dtw.py:71-106)
   71| def dtw_to_medoids(seqs: np.ndarray, medoid_seqs: np.ndarray, radius: int | None = None):
   72|     """
   73|     seqs: (n, N, C), medoid_seqs: (k, N, C)
   74|     returns labels (n,) and distances (n,)
   75|     """
   76|     n = seqs.shape[0]
   77|     k = medoid_seqs.shape[0]
   78|     labels = np.zeros(n, dtype=np.int32)
   79|     dists = np.zeros(n, dtype=np.float64)
   80|     if radius is None:
   81|         radius = sakoe_chiba_radius(seqs.shape[1])
   82| 
   83|     def _one(i: int):
   84|         best_d, best_c = 1e18, 0
   85|         si = seqs[i]
   86|         for c in range(k):
   87|             d = dtw_euclidean(si, medoid_seqs[c], radius=radius)
   88|             if d < best_d:
   89|                 best_d, best_c = d, c
   90|         return i, best_c, best_d
   91| 
   92|     try:
   93|         from concurrent.futures import ThreadPoolExecutor
   94|         import os
   95| 
   96|         workers = min(8, max(2, (os.cpu_count() or 4)))
   97|         with ThreadPoolExecutor(max_workers=workers) as ex:
   98|             for i, best_c, best_d in ex.map(_one, range(n), chunksize=max(1, n // (workers * 8))):
   99|                 labels[i] = best_c
  100|                 dists[i] = best_d
  101|     except Exception:
  102|         for i in range(n):
  103|             i2, best_c, best_d = _one(i)
  104|             labels[i2] = best_c
  105|             dists[i2] = best_d
  106|     return labels, dists

### research.ic003b_sequence_geometry.continuum:run_arm_c  (src/research/ic003b_sequence_geometry/continuum.py:61-85)
   61| def run_arm_c(X_flat: np.ndarray, X_sum: np.ndarray) -> dict[str, Any]:
   62|     r_flat = _pca_report(X_flat, "M-FLAT")
   63|     r_sum = _pca_report(X_sum, "Arm_S")
   64|     both_continuum = (
   65|         r_flat.get("cumvar_ge_half")
   66|         and r_flat.get("max_sil_lt_threshold")
   67|         and r_sum.get("cumvar_ge_half")
   68|         and r_sum.get("max_sil_lt_threshold")
   69|     )
   70|     either_discrete = (
   71|         (r_flat.get("max_kmeans_silhouette_on_pcs") or -1) >= CONTINUUM_MAX_SIL
   72|         or (r_sum.get("max_kmeans_silhouette_on_pcs") or -1) >= CONTINUUM_MAX_SIL
   73|     )
   74|     flags = []
   75|     if both_continuum:
   76|         flags.append("CONTINUUM_NOTE")
   77|     if either_discrete:
   78|         flags.append("DISCRETE_HINT")
   79|     return {
   80|         "arm": "C",
   81|         "reprs": {"M-FLAT": r_flat, "Arm_S": r_sum},
   82|         "flags": flags,
   83|         "CONTINUUM_NOTE": both_continuum,
   84|         "DISCRETE_HINT": either_discrete,
   85|     }

### research.ic003b_sequence_geometry.continuum:_pca_report  (src/research/ic003b_sequence_geometry/continuum.py:17-58)
   17| def _pca_report(X: np.ndarray, name: str) -> dict[str, Any]:
   18|     from sklearn.cluster import MiniBatchKMeans
   19|     from sklearn.decomposition import PCA
   20|     from sklearn.metrics import silhouette_score
   21|     from sklearn.preprocessing import StandardScaler
   22| 
   23|     X = np.nan_to_num(np.asarray(X, dtype=np.float64), nan=0.0, posinf=0.0, neginf=0.0)
   24|     Xs = StandardScaler().fit_transform(X)
   25|     n_comp = min(PCA_N_COMP, Xs.shape[0] - 1, Xs.shape[1])
   26|     if n_comp < 1:
   27|         return {"name": name, "error": "too_few_dims"}
   28|     pca = PCA(n_components=n_comp, random_state=SEED)
   29|     scores = pca.fit_transform(Xs)
   30|     cumvar = float(np.sum(pca.explained_variance_ratio_[: min(4, n_comp)]))
   31|     # silhouette of KMeans on PC scores
   32|     max_sil = -1.0
   33|     sil_by_k = {}
   34|     for k in K_GRID:
   35|         if len(scores) <= k:
   36|             continue
   37|         km = MiniBatchKMeans(n_clusters=k, random_state=SEED, n_init=5, batch_size=1024)
   38|         lab = km.fit_predict(scores)
   39|         if len(set(lab.tolist())) < 2:
   40|             sil_by_k[k] = -1.0
   41|             continue
   42|         s = float(
   43|             silhouette_score(
   44|                 scores, lab, sample_size=min(5000, len(scores)), random_state=SEED
   45|             )
   46|         )
   47|         sil_by_k[k] = s
   48|         max_sil = max(max_sil, s)
   49|     return {
   50|         "name": name,
   51|         "n_components": n_comp,
   52|         "explained_variance_ratio": [round(float(x), 4) for x in pca.explained_variance_ratio_],
   53|         "cumvar_4": round(cumvar, 4),
   54|         "max_kmeans_silhouette_on_pcs": round(max_sil, 4),
   55|         "silhouette_by_k": {str(k): round(v, 4) for k, v in sil_by_k.items()},
   56|         "cumvar_ge_half": cumvar >= CONTINUUM_CUMVAR_MIN,
   57|         "max_sil_lt_threshold": max_sil < CONTINUUM_MAX_SIL,
   58|     }
STUBS (callees outside this flow - signature + first docstring line only)
- research.ic003b_sequence_geometry.dtw:sakoe_chiba_radius  src/research/ic003b_sequence_geometry/dtw.py:9  `def sakoe_chiba_radius(N: int, frac: float = DTW_RADIUS_FRAC) -> int:`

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


============================== PACKET B-0244 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0244 (tier B) - root research.k23_table.heuristics:compute_heuristics
- Intended behaviour (spec):
  [research.k23_table] (authority: src/research/k23_table/table.py module docstring (pre-registration v1 sections 4-8))
  - Cells = (heuristic, bin, direction). S1 is vs the direction-matched pooled base, S2 vs the pooled long-only control; joint block bootstrap under two block schemes (A episode, B fixed 40-bar); reported CI = the LOWER of the two lower bounds, reported p = the LARGER p.
  - BH-FDR over eligible discovery cells; the holdout is read only after discovery verdicts exist.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): compute_heuristics -> _clamp -> _sigmoid -> _sign -> _bell -> fit_transition_kernel -> bars_in_state
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### research.k23_table.heuristics:compute_heuristics  (src/research/k23_table/heuristics.py:98-180)
   98| def compute_heuristics(
   99|     m: pd.DataFrame,
  100|     *,
  101|     cfg: Mapping,
  102|     fit_idx: np.ndarray,
  103|     valid_transitions: Mapping,
  104| ) -> tuple[pd.DataFrame, dict]:
  105|     """Return (frame with h1..h19 per bar, diagnostics). h19 is emitted per direction
  106|     as h19_long / h19_short. `fit_idx` = row positions of the discovery partition (#17)."""
  107|     from features.broker_clock import exchange_sessions_at, parse_exchange_session_windows
  108| 
  109|     ce = cfg["crt_engine"]
  110|     bt = cfg["backtest"]
  111|     diag: dict = {}
  112|     h = pd.DataFrame(index=m.index)
  113| 
  114|     h["h1"] = m["body_ratio"]
  115|     h["h2"] = _clamp(_sigmoid(CONV["h2_slope"] * (m["volume_ratio"] - 1.0))
  116|                      + CONV["h2_spike_weight"] * m["volume_spike"])
  117|     agree = np.where(_sign(m["ema_spread"]) == _sign(m["momentum_score"]), 1.0,
  118|                      CONV["h3_disagree_factor"])
  119|     h["h3"] = _sigmoid(m["trend_strength_z"] / CONV["h3_divisor"]) * agree
  120|     h["h4"] = (_sigmoid(m["macd_hist_z"] / CONV["h4_divisor"])
  121|                * (0.5 + 0.5 * _sign(m["macd_hist_raw"]) * _sign(m["rsi_14"] - 50.0)))
  122|     h["h5"] = _bell(m["volatility_ratio"], CONV["h5_center"], CONV["h5_width"])
  123|     h["h6"] = (1.0 + (2 * m["higher_high"] - 1 + 2 * m["lower_low"] - 1
  124|                       + 2 * m["break_of_structure"] - 1 + 2 * m["change_of_character"] - 1) / 4.0) / 2.0
  125|     h["h7"] = _clamp(m["liquidity_pressure_score"]
  126|                      * (1.0 + m["sweep_detected"] + 0.5 * m["double_sweep"]) / 1.5)
  127| 
  128|     absd = m[list(SMC_DISTANCE_COLS)].abs()
  129|     med = absd.median()  # all emitted bars, no outcome (pre-registration section 3, #8)
  130|     if (med <= 0).any():
  131|         raise ValueError(f"#8 median-normaliser is non-positive for {list(med[med <= 0].index)}")
  132|     diag["h8_medians"] = {k: float(v) for k, v in med.items()}
  133|     h["h8"] = _bell((absd / med).min(axis=1, skipna=True), 0.0, CONV["h8_width"])
  134| 
  135|     decay_window = int(bt["htf_candles_per_range"])
  136|     h["h9"] = _sigmoid(m["disp_strength"] - 1.0) * np.exp(-m["candles_since_sweep"] / decay_window)
  137| 
  138|     windows = parse_exchange_session_windows(bt["exchange_session_windows"])
  139|     ts = pd.to_datetime(m["timestamp"]).to_numpy()
  140|     sess = np.empty(len(m))
  141|     for i, t in enumerate(pd.DatetimeIndex(ts).to_pydatetime()):
  142|         act = set(exchange_sessions_at(t, windows))
  143|         sess[i] = 1.0 if ({"LONDON", "NEWYORK"} & act) else (
  144|             CONV["h10_tokyo_only"] if "TOKYO" in act else 0.0)
  145|     h["h10"] = sess
  146| 
  147|     dc = m["delta_close"].abs()
  148|     h["h11"] = dc / (dc + m["upper_wick"] + m["lower_wick"] + CONV["eps"])
  149|     h["h12"] = _clamp(0.5 + CONV["h12_factor"] * (
  150|         np.tanh(m["price_vs_ma20_z"] / CONV["h12_divisor"])
  151|         + np.tanh(m["price_vs_ma50_z"] / CONV["h12_divisor"])))
  152|     h["h13"] = (1.0 - 2.0 * (m["bb_position"] - 0.5).abs()) * _bell(m["bb_width_z"], 0.0, CONV["h13_width"])
  153|     reg = m[["volatility_regime_global_batch", "volatility_regime_expanding_causal",
  154|              "volatility_regime_rolling_causal"]]
  155|     h["h14"] = 1.0 - (reg.max(axis=1) - reg.min(axis=1)) / 2.0
  156|     h["h16"] = _sigmoid(CONV["h16_slope"] * (m["volume_range_proxy_ratio"] - 1.0))
  157| 
  158|     state = m["engine_state_after"].astype(str).to_numpy()
  159|     kern = fit_transition_kernel(state, np.asarray(fit_idx), valid_transitions)
  160|     diag["h17_outside_support_edges_discovery"] = {f"{a}->{b}": n for (a, b), n in kern["outside_support_edges"].items()}
  161|     h17 = np.full(len(m), np.nan)
  162|     for i in range(1, len(m)):
  163|         h17[i] = kern["prob"].get((state[i - 1], state[i]), 0.0)
  164|     h["h17"] = h17
  165| 
  166|     ttl = {
  167|         "SWEEP": float(ce["max_sweep_age_candles"]),
  168|         "EXPANSION": float(ce["max_expansion_age_candles"]),
  169|         "RETEST": float(ce["soft_conf_max_candles"]),
  170|         "SHADOW_PENDING": float(ce["pending_displacement_ttl_candles"]),
  171|     }
  172|     diag["h18_ttl_table"] = ttl
  173|     b = bars_in_state(state)
  174|     t_arr = np.array([ttl.get(s, np.nan) for s in state])
  175|     h["h18"] = np.where(np.isnan(t_arr), CONV["h18_no_ttl_score"], 1.0 - _clamp(b / t_arr))
  176| 
  177|     bias = m["parent_bias"].astype(str).to_numpy()
  178|     for d, tag in (("LONG", "long"), ("SHORT", "short")):
  179|         h[f"h19_{tag}"] = np.where(bias == "NONE", 0.5, np.where(bias == d, 1.0, 0.0))
  180|     return h, diag

### research.k23_table.heuristics:fit_transition_kernel  (src/research/k23_table/heuristics.py:73-95)
   73| def fit_transition_kernel(state: np.ndarray, fit_idx: np.ndarray, valid: Mapping) -> dict:
   74|     """Discovery-only empirical P(curr|prev), Laplace alpha over {legal exits} U {self-loop}."""
   75|     alpha = CONV["h17_alpha"]
   76|     names = {getattr(k, "name", str(k)): {getattr(x, "name", str(x)) for x in v}
   77|              for k, v in valid.items()}
   78|     counts: dict = {}
   79|     outside: dict = {}
   80|     for i in fit_idx:
   81|         if i == 0:
   82|             continue
   83|         prev, cur = state[i - 1], state[i]
   84|         support = names.get(prev, set()) | {prev}
   85|         if cur in support:
   86|             counts[(prev, cur)] = counts.get((prev, cur), 0) + 1
   87|         else:
   88|             outside[(prev, cur)] = outside.get((prev, cur), 0) + 1
   89|     prob = {}
   90|     for prev in {p for p, _ in counts} | set(names):
   91|         support = sorted(names.get(prev, set()) | {prev})
   92|         tot = sum(counts.get((prev, c), 0) for c in support) + alpha * len(support)
   93|         for c in support:
   94|             prob[(prev, c)] = (counts.get((prev, c), 0) + alpha) / tot
   95|     return {"prob": prob, "outside_support_edges": outside}

### research.k23_table.heuristics:bars_in_state  (src/research/k23_table/heuristics.py:58-64)
   58| def bars_in_state(state: np.ndarray) -> np.ndarray:
   59|     """1-based position inside the maximal contiguous run of one state (K29 derivation)."""
   60|     n = len(state)
   61|     out = np.ones(n, dtype=np.int64)
   62|     for i in range(1, n):
   63|         out[i] = out[i - 1] + 1 if state[i] == state[i - 1] else 1
   64|     return out
STUBS (callees outside this flow - signature + first docstring line only)
- features.broker_clock:parse_exchange_session_windows  src/features/broker_clock.py:133  `def parse_exchange_session_windows(raw: Mapping[str, Mapping[str, str]]) -> dict[str, ExchangeWindow]:`  - Validate + parse `backtest.exchange_session_windows`. Fail-closed: never guesses.
- features.broker_clock:exchange_sessions_at  src/features/broker_clock.py:162  `def exchange_sessions_at(`  - Names of every session whose EXCHANGE-local window contains this bar, in declared order.
TRIVIAL (omitted, <= 4 lines): _clamp, _sigmoid, _sign, _bell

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


============================== PACKET B-0245 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0245 (tier B) - root research.k23_table.table:split_masks
- Intended behaviour (spec):
  [research.k23_table] (authority: src/research/k23_table/table.py module docstring (pre-registration v1 sections 4-8))
  - Cells = (heuristic, bin, direction). S1 is vs the direction-matched pooled base, S2 vs the pooled long-only control; joint block bootstrap under two block schemes (A episode, B fixed 40-bar); reported CI = the LOWER of the two lower bounds, reported p = the LARGER p.
  - BH-FDR over eligible discovery cells; the holdout is read only after discovery verdicts exist.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): split_masks -> build_cells [i] -> heuristic_columns -> planted_gate [i] -> holdout_table -> assign_tiers
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### research.k23_table.table:split_masks  (src/research/k23_table/table.py:27-33)
   27| def split_masks(n: int) -> tuple[np.ndarray, np.ndarray]:
   28|     cut = int(n * DISC_FRAC)
   29|     disc = np.zeros(n, bool)
   30|     hold = np.zeros(n, bool)
   31|     disc[:cut] = True
   32|     hold[cut + EMBARGO:] = True
   33|     return disc, hold

### research.k23_table.table:build_cells  (src/research/k23_table/table.py:47-74)
   47| def build_cells(h: pd.DataFrame, disc: np.ndarray, valid: dict[str, np.ndarray]) -> list[dict]:
   48|     """Bin edges are fitted on the discovery partition only. Returns cell descriptors with a
   49|     full-length boolean membership mask (over all bars) restricted to valid-y units."""
   50|     cells: list[dict] = []
   51|     for hid, col, dfix in heuristic_columns(h):
   52|         x = h[col].to_numpy(dtype=float)
   53|         finite = np.isfinite(x)
   54|         if hid in DISCRETE_IDS:
   55|             lv = np.round(x, 6)
   56|             levels = np.unique(lv[disc & finite])
   57|             binidx = np.full(len(x), -1)
   58|             for k, v in enumerate(levels):
   59|                 binidx[finite & (lv == v)] = k
   60|             labels = [f"={v:g}" for v in levels]
   61|         else:
   62|             edges = np.unique(np.quantile(x[disc & finite], [0.25, 0.5, 0.75]))
   63|             binidx = np.where(finite, np.digitize(x, edges), -1)
   64|             nb = len(edges) + 1
   65|             los = ["-inf"] + [f"{e:.6g}" for e in edges]
   66|             his = [f"{e:.6g}" for e in edges] + ["inf"]
   67|             labels = [f"[{a},{b})" for a, b in zip(los, his)]
   68|         for d in DIRS:
   69|             if dfix not in ("*", d):
   70|                 continue
   71|             for k, lab in enumerate(labels):
   72|                 cells.append({"h": hid, "col": col, "bin": lab, "dir": d,
   73|                               "mask": (binidx == k) & valid[d]})
   74|     return cells

### research.k23_table.table:heuristic_columns  (src/research/k23_table/table.py:36-44)
   36| def heuristic_columns(h: pd.DataFrame) -> list[tuple[int, str, str]]:
   37|     """(id, column, direction-or-'*'). h19 is per direction; every other heuristic is per bar."""
   38|     cols = []
   39|     for i in HEURISTIC_IDS:
   40|         if i == 19:
   41|             cols += [(19, "h19_long", "long"), (19, "h19_short", "short")]
   42|         else:
   43|             cols.append((i, f"h{i}", "*"))
   44|     return cols

### research.k23_table.table:planted_gate  (src/research/k23_table/table.py:200-218)
  200| def planted_gate(part: Partition, cells: list[dict], y: dict, valid: dict, disc_df: pd.DataFrame,
  201|                  hold_part: Partition, deltas=(0.30, 0.10), n_cells: int = 5) -> list[dict]:
  202|     """Plant +delta in a few eligible cells (all bars, so holdout confirms) and require recovery."""
  203|     elig = np.flatnonzero(disc_df["eligible"].to_numpy())
  204|     order = elig[np.argsort(-disc_df["n"].to_numpy()[elig], kind="stable")]
  205|     picks = [int(order[i]) for i in np.linspace(0, len(order) - 1, n_cells).astype(int)]
  206|     results = []
  207|     for delta in deltas:
  208|         for j in picks:
  209|             yp = {d: y[d].copy() for d in DIRS}
  210|             d = cells[j]["dir"]
  211|             yp[d] = np.where(cells[j]["mask"], yp[d] + delta, yp[d])
  212|             dd = discovery_table(part, cells, yp, valid)
  213|             hh = holdout_table(hold_part, cells, yp, valid)
  214|             t = assign_tiers(dd, hh)
  215|             results.append({"delta": delta, "cell": j, "h": cells[j]["h"], "bin": cells[j]["bin"], "dir": d,
  216|                             "tier": str(t.loc[j, "tier"]), "S1_lo": float(t.loc[j, "S1_lo"]),
  217|                             "bh": bool(t.loc[j, "bh"])})
  218|     return results

### research.k23_table.table:assign_tiers  (src/research/k23_table/table.py:187-197)
  187| def assign_tiers(disc: pd.DataFrame, hold: pd.DataFrame) -> pd.DataFrame:
  188|     df = pd.concat([disc.reset_index(drop=True), hold.reset_index(drop=True)], axis=1)
  189|     hold_ok = (df["h_n"] >= HOLD_MIN_UNITS) & (df["h_n_ep"] >= HOLD_MIN_EPISODES)
  190|     info_disc = df["eligible"] & df["bh"] & (df["S1_lo"] > 0)
  191|     info = info_disc & hold_ok & (df["h_S1"] > 0)
  192|     cons = (info & (df["cell_mean"] > 0) & (df["cm_lo"] > 0) & (df["S2_lo"] > 0)
  193|             & (df["h_cell_mean"] > 0) & (df["h_S2"] > 0))
  194|     df["tier"] = np.where(cons, "CONSUMABLE", np.where(info, "INFORMATION",
  195|                  np.where(info_disc & ~hold_ok, "HOLDOUT_INSUFFICIENT", "NO_CLAIM")))
  196|     df.loc[~df["eligible"], "tier"] = "INSUFFICIENT"
  197|     return df
STUBS (callees outside this flow - signature + first docstring line only)
- research.k23_table.table:discovery_table  src/research/k23_table/table.py:162  `def discovery_table(part: Partition, cells: list[dict], y: dict, valid: dict) -> pd.DataFrame:`
- research.k23_table.table:_boot  src/research/k23_table/table.py:97  `def _boot(part: Partition, cells: list[dict], y: dict[str, np.ndarray], valid: dict[str, np.ndarray],`  - Point estimates + two-scheme bootstrap stats for the cells of ONE partition.
TRIVIAL (omitted, <= 4 lines): holdout_table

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


============================== PACKET B-0246 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0246 (tier B) - root research.k23_table.table:Partition.__init__
- Intended behaviour (spec):
  [research.k23_table] (authority: src/research/k23_table/table.py module docstring (pre-registration v1 sections 4-8))
  - Cells = (heuristic, bin, direction). S1 is vs the direction-matched pooled base, S2 vs the pooled long-only control; joint block bootstrap under two block schemes (A episode, B fixed 40-bar); reported CI = the LOWER of the two lower bounds, reported p = the LARGER p.
  - BH-FDR over eligible discovery cells; the holdout is read only after discovery verdicts exist.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): Partition.__init__ -> _block_ids -> episode_ids
- Called from: research.k23_table.table:permutation_gate

CODE (only these functions are under review; STUBS are context only)
### research.k23_table.table:Partition.__init__  (src/research/k23_table/table.py:85-94)
   85|     def __init__(self, bars: np.ndarray, state: np.ndarray, code: int):
   86|         self.bars = bars
   87|         self.scheme = {}
   88|         for si, s in enumerate(("A", "B")):
   89|             bi = _block_ids(s, state, bars)
   90|             nb = int(bi.max()) + 1
   91|             rng = np.random.default_rng(SEED + 100 * code + si)
   92|             W = rng.multinomial(nb, np.full(nb, 1.0 / nb), size=B_DRAWS).astype(np.float64)
   93|             Bm = sparse.csr_matrix((np.ones(len(bars)), (np.arange(len(bars)), bi)), shape=(len(bars), nb))
   94|             self.scheme[s] = {"bi": bi, "nb": nb, "W": W, "Bm": Bm}
TRIVIAL (omitted, <= 4 lines): _block_ids, episode_ids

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

