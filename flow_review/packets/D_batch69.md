EPIC-86 TIER D batch 69 (wave D2): 3 flows, ~984 lines.
TIER D SCOPE: these are thin script wrappers. Review ONLY argv -> call meaning: wrong default, wrong path, wrong unit passed, wrong function called, silent swallow. Do NOT review the internals of callee functions outside the code shown. Reply per flow with the table, then 'Need to see'. Do not re-report KNOWN items.


============================== PACKET D-0149 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0149 (tier D) - root scripts.analysis.phase1_resolver_replay_evidence:_profit_factor
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.analysis] (authority: CLAUDE.md 1.5 (lint is semantic), 6.1, 6.5; F-022, F-047, F-054)
  - Analysis scripts are observation tools: READ-ONLY with respect to src/, configs/production/ and registries unless they declare a --write/--write-stubs flag.
  - feature_math_lint / behavior_census / script_census / config_reachability are the repo lint family; their CLI flags map to the documented modes in CLAUDE.md 1.5 and 2 (e.g. script_census --write-stubs then seed_script_registry.py).
  - Findings-citing probes must read the corpus/artifact the finding names (F-067 probe: full XAUUSD corpus; F-072: FM-074 atr_absolute).
  - Feature-DAG certification state is an append-only ledger; reseeding it wipes certification rows (F-054).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _profit_factor -> _count_key [i] -> _render_md [i]
- Called from: scripts.analysis.phase1_resolver_replay_evidence:main

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.phase1_resolver_replay_evidence:_count_key  (scripts/analysis/phase1_resolver_replay_evidence.py:1302-1308)
 1302| def _count_key(rows: list[dict], key: str) -> dict[str, int]:
 1303|     out: dict[str, int] = {}
 1304|     for r in rows:
 1305|         k = r.get(key)
 1306|         name = "none" if k is None else str(k)
 1307|         out[name] = out.get(name, 0) + 1
 1308|     return out

### scripts.analysis.phase1_resolver_replay_evidence:_render_md  (scripts/analysis/phase1_resolver_replay_evidence.py:777-895)
  777| def _render_md(artifact: dict) -> str:
  778|     sb = artifact["scoreboard"]
  779|     cc = artifact["case_call"]
  780|     arm_order = (
  781|         "Engine-Atlas",
  782|         "Resolver-Memory",
  783|         "Resolver-TrendBias",
  784|         "Always-Long",
  785|     )
  786|     lines = [
  787|         "# Phase-1 four-arm resolver replay evidence note",
  788|         "",
  789|         f"**run_id:** `{artifact['run_id']}`",
  790|         "",
  791|         "**Claim class:** DESCRIPTIVE_ONLY · `economic_claims_allowed: false` · authority: none",
  792|         "",
  793|         "Frozen standing contract: Unit=ENTRY · Corpus=Phase-1 · Horizon=H20 · Cost=SEM-015 TIMEOUT · "
  794|         "Control=Always-Long (stride H20).",
  795|         "",
  796|         "Arms (separate event generators; Resolver EXP ⊄ Engine EXP):",
  797|         "- **Engine-Atlas** — EXP entry + atlas direction (mostly DISP→EXP)",
  798|         "- **Resolver-Memory** — SHADOW→EXP + `pending_displacement_dir` (strict_memory; skip trend_bias fill)",
  799|         "- **Resolver-TrendBias** — SHADOW→EXP + `trend_bias` sign",
  800|         "- **Always-Long** — stride H20 on the same `close_at_horizon` / SEM-015 TIMEOUT path",
  801|         "",
  802|         "coverage = n_entries / eligible corpus. Never Resolver-n / Engine-n.",
  803|         "Every arm prints n | coverage | expectancy | PF | win rate, including ugly / n<30 cells.",
  804|         "",
  805|         f"**source_run_id (dual-construction parquet):** `{artifact['provenance'].get('source_run_id')}`",
  806|         "",
  807|         "## Scoreboard",
  808|         "",
  809|         "| Arm | n | coverage % | expectancy | PF | win rate | power |",
  810|         "|---|---:|---:|---:|---:|---:|---|",
  811|     ]
  812|     for key in arm_order:
  813|         r = sb[key]
  814|         e = f"{r['expectancy']:+.6f}" if r["expectancy"] is not None else "n/a"
  815|         pf = f"{r['PF']:.4f}" if r["PF"] is not None else "n/a"
  816|         wr = f"{r['win_rate']:.4f}" if r["win_rate"] is not None else "n/a"
  817|         lines.append(
  818|             f"| {key} | {r['n']} | {r['coverage_pct']:.4f} | {e} | {pf} | {wr} | {r['power']} |"
  819|         )
  820|     lines += [
  821|         "",
  822|         f"**n_eligible_corpus (H20-walkable bars):** {artifact['n_eligible_corpus']}",
  823|         f"**n_resolver_shadow_exp (universe for Memory/TrendBias before strict_memory):** "
  824|         f"{artifact['n_resolver_shadow_exp']}",
  825|         f"**n_engine_atlas_exp:** {artifact['n_engine_atlas_exp']}",
  826|         "",
  827|         "## Object attribution (frozen)",
  828|         "",
  829|         "- Engine EXP = mostly DISP→EXP (plus a small SHADOW_EXPANSION_CONFIRMED remainder).",
  830|         "- Resolver EXP = SHADOW→EXP. 0 DISP→EXP on this resolver object.",
  831|         "- A result on one arm is not a result about the other construction's EXPANSION label.",
  832|         "",
  833|         "## Direction attribution (this run)",
  834|         "",
  835|         f"- Engine atlas `from_state`: `{artifact.get('engine_from_state_counts')}` "
  836|         "(the 6 shadow-resume collapses are labeled SWEEP→EXP in the atlas, not SHADOW_PENDING).",
  837|         f"- strict_memory skips: `{artifact.get('strict_memory_skip_counts')}`",
  838|         f"- Memory vs TrendBias direction agree: "
  839|         f"`{artifact.get('memory_trendbias_dir_agree')}` / `{artifact.get('n_resolver_shadow_exp')}`",
  840|         "",
  841|         "## Cases A–D (interpretive only; Memory / TrendBias vs Always-Long)",
  842|         "",
  843|     ]
  844|     for k, v in artifact["cases_rubric"].items():
  845|         mark = " **← CALL**" if k == cc["case"] else ""
  846|         lines.append(f"- **Case {k}:** {v}{mark}")
  847|     lines += [
  848|         "",
  849|         f"**Case call: {cc['case']}**",
  850|         "",
  851|         f"- Memory expectancy: `{cc.get('memory_expectancy')}`",
  852|         f"- TrendBias expectancy: `{cc.get('trendbias_expectancy')}`",
  853|         f"- Always-Long expectancy: `{cc.get('always_long_expectancy')}`",
  854|         f"- Memory beats control: `{cc.get('memory_beats_control')}`",
  855|         f"- TrendBias beats control: `{cc.get('trendbias_beats_control')}`",
  856|         "",
  857|         cc.get("note", ""),
  858|         "",
  859|         "## SUPERSEDED object (do not reuse as this scoreboard)",
  860|         "",
  861|         "The 2026-09-09 n=6 scoreboard captured **engine** `SHADOW_EXPANSION_CONFIRMED` "
  862|         "via `StateMachine.try_shadow_pending_to_expansion`. That is not Resolver EXP. "
  863|         "See `docs/research/phase1_resolver_replay_n6_funnel_diagnostic.md`. Kept, not deleted.",
  864|         "",
  865|         "## How to run",
  866|         "",
  867|         "```powershell",
  868|         "cd D:\\Tradelatest",
  869|         "$env:PYTHONPATH='D:\\Tradelatest'",
  870|         ".\\venv\\Scripts\\python.exe scripts\\analysis\\phase1_resolver_replay_evidence.py",
  871|         "```",
  872|         "",
  873|         "## Provenance",
  874|         "",
  875|         f"- run_id: `{artifact['run_id']}`",
  876|         f"- source_run_id: `{artifact['provenance'].get('source_run_id')}`",
  877|         f"- csv_sha256: `{artifact['provenance']['csv_sha256']}`",
  878|         f"- cost: `{artifact['provenance']['cost_model_provenance'].get('ontology_id')}` "
  879|         f"({artifact['provenance']['cost_model_provenance'].get('status')})",
  880|         f"- config_version: `{artifact['provenance']['config_version']}`",
  881|         f"- git_sha: `{artifact['provenance'].get('git_sha')}` tree_dirty=`{artifact['provenance'].get('tree_dirty')}`",
  882|         f"- generated_at (UTC): `{artifact['generated_at']}`",
  883|         f"- resolver replay mismatches: `{artifact['provenance'].get('n_state_mismatch')}`",
  884|         "",
  885|         "## Forbidden-work confirmation",
  886|         "",
  887|         "All forbidden flags in the JSON artifact are `false` "
  888|         "(no continuous_disp flip, no CHoCH, no occupancy reopen, no parity optimize, "
  889|         "no April reclassify, no TV forensic adjudicator, no economic promotion, no UI/L-003).",
  890|         "",
  891|         "---",
  892|         "No economic promotion language. Measure-before-promote. Cases A–D only.",
  893|         "",
  894|     ]
  895|     return "\n".join(lines)
STUBS (callees outside this flow - signature + first docstring line only)
- research.probes.scoreboard:profit_factor  src/research/probes/scoreboard.py:7  `def profit_factor(xs: list[float], pf_cap: float = 9999.0) -> float:`
TRIVIAL (omitted, <= 4 lines): _profit_factor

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


============================== PACKET D-0153 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0153 (tier D) - root scripts.analysis.phase1_run1_feature_truth:_ast_assign_targets
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.analysis] (authority: CLAUDE.md 1.5 (lint is semantic), 6.1, 6.5; F-022, F-047, F-054)
  - Analysis scripts are observation tools: READ-ONLY with respect to src/, configs/production/ and registries unless they declare a --write/--write-stubs flag.
  - feature_math_lint / behavior_census / script_census / config_reachability are the repo lint family; their CLI flags map to the documented modes in CLAUDE.md 1.5 and 2 (e.g. script_census --write-stubs then seed_script_registry.py).
  - Findings-citing probes must read the corpus/artifact the finding names (F-067 probe: full XAUUSD corpus; F-072: FM-074 atr_absolute).
  - Feature-DAG certification state is an append-only ledger; reseeding it wipes certification rows (F-054).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _ast_assign_targets -> _function_defs [i] -> build_quantities_from_authorities [i] -> discover_producers_consumers [i]
- Called from: scripts.analysis.phase1_run1_feature_truth:run_1b, scripts.analysis.phase1_run1_feature_truth:scan_python_file

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.phase1_run1_feature_truth:_ast_assign_targets  (scripts/analysis/phase1_run1_feature_truth.py:290-299)
  290| def _ast_assign_targets(node: ast.AST) -> list[str]:
  291|     names: list[str] = []
  292|     if isinstance(node, ast.Name):
  293|         names.append(node.id)
  294|     elif isinstance(node, (ast.Tuple, ast.List)):
  295|         for e in node.elts:
  296|             names.extend(_ast_assign_targets(e))
  297|     elif isinstance(node, ast.Attribute):
  298|         names.append(node.attr)
  299|     return names

### scripts.analysis.phase1_run1_feature_truth:_function_defs  (scripts/analysis/phase1_run1_feature_truth.py:320-332)
  320| def _function_defs(tree: ast.AST, rel: str) -> list[dict]:
  321|     out = []
  322|     for n in ast.walk(tree):
  323|         if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
  324|             out.append(
  325|                 {
  326|                     "file": rel,
  327|                     "function": n.name,
  328|                     "lineno": n.lineno,
  329|                     "is_private": n.name.startswith("_"),
  330|                 }
  331|             )
  332|     return out

### scripts.analysis.phase1_run1_feature_truth:build_quantities_from_authorities  (scripts/analysis/phase1_run1_feature_truth.py:389-602)
  389| def build_quantities_from_authorities() -> list[dict]:
  390|     """Hand-curated + code-backed quantity records (semantic, not text-hit)."""
  391|     qs: list[dict] = []
  392| 
  393|     def add(**kw):
  394|         qs.append(kw)
  395| 
  396|     # OHLCV raw
  397|     for name in ("open", "high", "low", "close"):
  398|         add(
  399|             id=f"Q-RAW-{name.upper()}",
  400|             names=[name],
  401|             source_fields=[name],
  402|             formula=f"passthrough {name}",
  403|             parameters={},
  404|             temporal="t",
  405|             normalization=None,
  406|             fallback=None,
  407|             units="price",
  408|             impl=["FeaturePipeline"],
  409|             class_="UNIQUE_CANONICAL_CANDIDATE",
  410|             evidence=["feature_pipeline.py", "feature_schema CANONICAL"],
  411|         )
  412|     add(
  413|         id="Q-VOL-TICK",
  414|         names=["volume"],
  415|         source_fields=["volume"],
  416|         formula="source tick_volume passthrough when non-all-zero",
  417|         parameters={},
  418|         temporal="t",
  419|         normalization=None,
  420|         fallback=None,
  421|         units="tick_count",
  422|         impl=["FeaturePipeline.compute_volume_features", "mt5"],
  423|         class_="UNIQUE_CANONICAL_CANDIDATE",
  424|         evidence=["feature_pipeline T-003 gate"],
  425|     )
  426|     add(
  427|         id="Q-VOL-PROXY-T003",
  428|         names=["volume"],
  429|         source_fields=["high", "low"],
  430|         formula="high-low when volume all-zero (T-003)",
  431|         parameters={},
  432|         temporal="t",
  433|         normalization=None,
  434|         fallback="same column name volume",
  435|         units="price_range_proxy",
  436|         impl=["FeaturePipeline.compute_volume_features"],
  437|         class_="FORMULA_COLLISION",
  438|         evidence=["PASS-A", "feature_pipeline"],
  439|     )
  440|     add(
  441|         id="Q-VOL-RANGE-PROXY-SEPARATE",
  442|         names=["volume_range_proxy"],
  443|         source_fields=["high", "low"],
  444|         formula="high-low explicit proxy identity (contract FEAT-VOLUME_RANGE_PROXY)",
  445|         parameters={},
  446|         temporal="t",
  447|         normalization=None,
  448|         fallback=None,
  449|         units="price",
  450|         impl=["FeatureContract v1 separation intent"],
  451|         class_="UNIQUE_CANONICAL_CANDIDATE",
  452|         evidence=["feature_contract_v1", "FC-0 SEP-B"],
  453|     )
  454|     # Indicators
  455|     add(id="Q-EMA-FAST", names=["ema_fast"], source_fields=["close"], formula="EWM span=9", parameters={"span": 9}, temporal="t", normalization=None, fallback=None, units="price", impl=["FeaturePipeline"], class_="UNIQUE_CANONICAL_CANDIDATE", evidence=["feature_pipeline"])
  456|     add(id="Q-EMA-SLOW", names=["ema_slow"], source_fields=["close"], formula="EWM span=21", parameters={"span": 21}, temporal="t", normalization=None, fallback=None, units="price", impl=["FeaturePipeline"], class_="UNIQUE_CANONICAL_CANDIDATE", evidence=["feature_pipeline"])
  457|     add(id="Q-ATR", names=["atr", "atr_14"], source_fields=["high", "low", "close"], formula="rolling mean TR 14", parameters={"period": 14}, temporal="t", normalization=None, fallback="NaN warmup", units="price", impl=["FeaturePipeline"], class_="UNIQUE_CANONICAL_CANDIDATE", evidence=["feature_pipeline"])
  458|     add(id="Q-VOL-RATIO", names=["volume_ratio"], source_fields=["volume"], formula="volume / rolling_mean(volume,20)", parameters={"window": 20}, temporal="t", normalization=None, fallback=None, units="ratio", impl=["FeaturePipeline"], class_="UNIQUE_CANONICAL_CANDIDATE", evidence=["inherits volume semantic risk"])
  459|     add(id="Q-VOL-SPIKE", names=["volume_spike"], source_fields=["volume_ratio"], formula="volume_ratio > threshold binary", parameters={}, temporal="t", normalization=None, fallback=None, units="binary", impl=["FeaturePipeline"], class_="UNIQUE_CANONICAL_CANDIDATE", evidence=[])
  460|     add(id="Q-EMA-SPREAD", names=["ema_spread"], source_fields=["close"], formula="(ema_fast-ema_slow)/(atr*close)", parameters={}, temporal="t", normalization=None, fallback="NaN atr warmup", units="ratio", impl=["FeaturePipeline", "derived_math"], class_="UNIQUE_CANONICAL_CANDIDATE", evidence=["FM registry"])
  461|     add(id="Q-MOMENTUM", names=["momentum_score"], source_fields=["close"], formula="(close-close.shift(14))/(atr*close)", parameters={"lookback": 14}, temporal="t", normalization=None, fallback="NaN", units="ratio", impl=["FeaturePipeline", "derived_math"], class_="UNIQUE_CANONICAL_CANDIDATE", evidence=[])
  462|     add(id="Q-RSI", names=["rsi_14"], source_fields=["close"], formula="RSI 14", parameters={"period": 14}, temporal="t", normalization=None, fallback=None, units="index", impl=["FeaturePipeline"], class_="UNIQUE_CANONICAL_CANDIDATE", evidence=[])
  463|     add(id="Q-MACD-L", names=["macd_line"], source_fields=["close"], formula="EMA12-EMA26", parameters={}, temporal="t", normalization=None, fallback=None, units="price", impl=["FeaturePipeline"], class_="UNIQUE_CANONICAL_CANDIDATE", evidence=[])
  464|     add(id="Q-MACD-S", names=["macd_signal"], source_fields=["close"], formula="EMA9 of macd_line", parameters={}, temporal="t", normalization=None, fallback=None, units="price", impl=["FeaturePipeline"], class_="UNIQUE_CANONICAL_CANDIDATE", evidence=[])
  465|     add(id="Q-MACD-H", names=["macd_hist"], source_fields=["close"], formula="macd_line-macd_signal", parameters={}, temporal="t", normalization=None, fallback=None, units="price", impl=["FeaturePipeline"], class_="UNIQUE_CANONICAL_CANDIDATE", evidence=[])
  466|     add(id="Q-TREND-BIAS", names=["trend_bias"], source_fields=["close"], formula="sign(ema_fast-ema_slow)", parameters={}, temporal="t", normalization=None, fallback=None, units="sign", impl=["FeaturePipeline"], class_="UNIQUE_CANONICAL_CANDIDATE", evidence=[])
  467|     add(id="Q-TREND-STR", names=["trend_strength_z"], source_fields=["close"], formula="ma slope / atr style", parameters={"ma": 20}, temporal="t", normalization=None, fallback=None, units="ratio", impl=["FeaturePipeline"], class_="UNIQUE_CANONICAL_CANDIDATE", evidence=[])
  468|     add(id="Q-VOLATILITY-RATIO", names=["volatility_ratio"], source_fields=["high", "low", "close"], formula="atr / close or related", parameters={}, temporal="t", normalization=None, fallback=None, units="ratio", impl=["FeaturePipeline"], class_="UNIQUE_CANONICAL_CANDIDATE", evidence=[])
  469| 
  470|     # Swings temporal family
  471|     add(
  472|         id="Q-SWING-CENTER",
  473|         names=["swing_high", "swing_low"],
  474|         source_fields=["high", "low"],
  475|         formula=f"rolling(center=True,k={SWING_WINDOW}) extremum equality",
  476|         parameters={"SWING_WINDOW": SWING_WINDOW},
  477|         temporal="t with future k (legacy publish)",
  478|         normalization=None,
  479|         fallback="0",
  480|         units="binary",
  481|         impl=["FeaturePipeline.compute_structure_liquidity"],
  482|         class_="TEMPORAL_SEMANTIC_COLLISION",
  483|         evidence=["center=True", "PASS-A"],
  484|     )
  485|     add(
  486|         id="Q-SWING-CAUSAL-ENV",
  487|         names=["swing_high", "swing_low"],
  488|         source_fields=["high", "low"],
  489|         formula="center + shift(k) when TRUST_SWING_CAUSAL=1",
  490|         parameters={"env": "TRUST_SWING_CAUSAL"},
  491|         temporal="delayed causal",
  492|         normalization=None,
  493|         fallback="0",
  494|         units="binary",
  495|         impl=["FeaturePipeline env branch"],
  496|         class_="CONFIG_DEPENDENT_IDENTITY",
  497|         evidence=["feature_pipeline"],
  498|     )
  499|     for n in (
  500|         "higher_high", "lower_low", "break_of_structure", "liquidity_sweep",
  501|         "sweep_detected", "double_sweep", "liquidity_distance",
  502|         "liquidity_pressure_score", "candles_since_sweep",
  503|     ):
  504|         add(
  505|             id=f"Q-STRUCT-{n.upper()}",
  506|             names=[n],
  507|             source_fields=["high", "low", "close"],
  508|             formula=f"structure derived; inherits swing temporal semantic ({n})",
  509|             parameters={"SWING_WINDOW": SWING_WINDOW},
  510|             temporal="inherits swing",
  511|             normalization=None,
  512|             fallback="0",
  513|             units="mixed",
  514|             impl=["FeaturePipeline.compute_structure_liquidity / retest"],
  515|             class_="TEMPORAL_SEMANTIC_COLLISION",
  516|             evidence=["FC-0.5 dependency graph"],
  517|         )
  518|     add(
  519|         id="Q-INTER-LAST-SWING-H",
  520|         names=["last_swing_high_price", "last_swing_high"],
  521|         source_fields=["high"],
  522|         formula="ffill high where swing_high",
  523|         parameters={},
  524|         temporal="inherits swing",
  525|         normalization=None,
  526|         fallback=None,
  527|         units="price",
  528|         impl=["FeaturePipeline intermediate"],
  529|         class_="TEMPORAL_SEMANTIC_COLLISION",
  530|         evidence=["not in CANONICAL_FEATURES vector"],
  531|     )
  532|     add(
  533|         id="Q-INTER-LAST-SWING-L",
  534|         names=["last_swing_low_price", "last_swing_low"],
  535|         source_fields=["low"],
  536|         formula="ffill low where swing_low",
  537|         parameters={},
  538|         temporal="inherits swing",
  539|         normalization=None,
  540|         fallback=None,
  541|         units="price",
  542|         impl=["FeaturePipeline intermediate"],
  543|         class_="TEMPORAL_SEMANTIC_COLLISION",
  544|         evidence=[],
  545|     )
  546|     add(
  547|         id="Q-INTER-RETEST-FLAG",
  548|         names=["retest_flag"],
  549|         source_fields=["close"],
  550|         formula="retest condition after sweep",
  551|         parameters={},
  552|         temporal="inherits swing",
  553|         normalization=None,
  554|         fallback=None,
  555|         units="binary",
  556|         impl=["FeaturePipeline"],
  557|         class_="TEMPORAL_SEMANTIC_COLLISION",
  558|         evidence=[],
  559|     )
  560| 
  561|     # Body geometry
  562|     add(id="Q-BODY-SIZE", names=["body_size"], source_fields=["open", "close"], formula="abs(close-open)", parameters={}, temporal="t", normalization=None, fallback=None, units="price", impl=["FeaturePipeline", "candle_math"], class_="UNIQUE_CANONICAL_CANDIDATE", evidence=[])
  563|     add(id="Q-WICK-SIZE", names=["wick_size"], source_fields=["high", "low"], formula="range or wick component (verify)", parameters={}, temporal="t", normalization=None, fallback=None, units="price", impl=["FeaturePipeline", "candle_math"], class_="UNIQUE_CANONICAL_CANDIDATE", evidence=["F-046 body_ratio canonical body/range"])
  564|     add(id="Q-BODY-RATIO", names=["body_ratio"], source_fields=["open", "high", "low", "close"], formula="body/range [0,1]", parameters={}, temporal="t", normalization=None, fallback="0", units="ratio", impl=["candle_math", "FeaturePipeline", "CRT"], class_="INTENTIONAL_ALIAS", evidence=["F-046 unified candle_math"])
  565|     add(id="Q-BODY-RATIO-NONCANON-LIVE", names=["body_ratio"], source_fields=["open", "high", "low", "close"], formula="body/total_wick (GD-001 live_engine_hook path)", parameters={}, temporal="t", normalization=None, fallback=None, units="ratio", impl=["live_engine_hook non-canonical"], class_="LIVE_LOCAL_DUPLICATE", evidence=["F-047 GD-001", "live_engine_hook"])
  566| 
  567|     # FM-020 / 028
  568|     add(id="Q-FM020", names=["disp_strength"], source_fields=["open", "close"], formula="body/(atr*close) clip 0..3", parameters={"clip": [0, 3]}, temporal="t", normalization=None, fallback="NaN atr", units="ratio", impl=["FeaturePipeline", "derived_math.disp_strength"], class_="UNIQUE_CANONICAL_CANDIDATE", evidence=["FM-020"])
  569|     add(id="Q-FM028", names=["displacement_atr_ratio", "disp_strength", "disp_str"], source_fields=["high", "low"], formula="candle_range/atr", parameters={}, temporal="CRT retest", normalization=None, fallback="0", units="ratio", impl=["derived_math.displacement_atr_ratio", "crt_engine_v2"], class_="FORMULA_COLLISION", evidence=["FM-028", "CH-002"])
  570|     add(id="Q-FM021", names=["retest_depth"], source_fields=["close"], formula="|close-ema|/(atr*close) if retest else 0", parameters={}, temporal="t inherits swing via retest_flag", normalization=None, fallback="0", units="ratio", impl=["FeaturePipeline", "derived_math.retest_depth"], class_="UNIQUE_CANONICAL_CANDIDATE", evidence=["FM-021", "LEAKING transitive"])
  571|     add(id="Q-FM027", names=["displacement_retrace", "retest_depth"], source_fields=["open", "close"], formula="cross-candle retrace to disp open", parameters={}, temporal="CRT retest", normalization=None, fallback="0", units="ratio", impl=["derived_math.displacement_retrace", "crt_engine_v2"], class_="FORMULA_COLLISION", evidence=["FM-027", "CH-002"])
  572| 
  573|     # Vol regime family
  574|     add(id="Q-VR-GLOBAL", names=["volatility_regime"], source_fields=["atr"], formula="global atr rank tercile", parameters={}, temporal="full batch", normalization=None, fallback=None, units="class_0_2", impl=["FeaturePipeline default"], class_="TEMPORAL_SEMANTIC_COLLISION", evidence=["GLOBAL_FIT", "PASS-A"])
  575|     add(id="Q-VR-EXPAND", names=["volatility_regime"], source_fields=["atr"], formula="expanding atr rank", parameters={"env": "expanding"}, temporal="causal expanding", normalization=None, fallback=None, units="class_0_2", impl=["FeaturePipeline TRUST_VOLREGIME_CAUSAL"], class_="CONFIG_DEPENDENT_IDENTITY", evidence=[])
  576|     add(id="Q-VR-ROLL", names=["volatility_regime"], source_fields=["atr"], formula="rolling(N) atr rank", parameters={"env": "rolling", "N": 200}, temporal="causal rolling", normalization=None, fallback=None, units="class_0_2", impl=["FeaturePipeline TRUST_VOLREGIME_CAUSAL"], class_="CONFIG_DEPENDENT_IDENTITY", evidence=["FC-0.5 provisional N=200 not frozen canonical"])
  577| 
  578|     # Context
  579|     add(id="Q-SESSION", names=["session"], source_fields=["timestamp"], formula="Asia/London/NY hour buckets", parameters={}, temporal="calendar t", normalization=None, fallback=None, units="enum", impl=["FeaturePipeline"], class_="UNIQUE_CANONICAL_CANDIDATE", evidence=[])
  580|     add(id="Q-HOUR", names=["hour_of_day"], source_fields=["timestamp"], formula="hour", parameters={}, temporal="calendar t", normalization=None, fallback=None, units="hour", impl=["FeaturePipeline"], class_="UNIQUE_CANONICAL_CANDIDATE", evidence=[])
  581| 
  582|     # Model-local
  583|     add(id="Q-GAUSS-3", names=["ema_fast", "ema_slow", "momentum_score"], source_fields=["close"], formula="live heuristic 3-feature vote", parameters={}, temporal="t", normalization=None, fallback=None, units="score", impl=["ema_momentum_kernel"], class_="MODEL_LOCAL_DUPLICATE", evidence=["active_models gaussian live"])
  584|     add(id="Q-GAUSS-38", names=["CANONICAL_FEATURES"], source_fields=["pipeline vector"], formula="38-dim NB experimental", parameters={}, temporal="unknown train", normalization="artifact scaler", fallback=None, units="vector", impl=["gaussian registry"], class_="UNKNOWN", evidence=["train lineage not recovered in RUN1"])
  585|     add(id="Q-BITNET-6", names=["body_ratio", "retest_depth", "disp_strength", "atr", "candles_since_sweep", "double_sweep"], source_fields=["mixed"], formula="BitNet hard-reject inputs; CRT may alias FM-027/028 into names", parameters={}, temporal="CRT", normalization=None, fallback=None, units="mixed", impl=["BitNetZoneGate", "crt bitnet map"], class_="UNINTENTIONAL_ALIAS", evidence=["use_bitnet false", "FC-0.5"])
  586|     add(id="Q-RR-POLARITY", names=["rr_ratio"], source_fields=["OHLC"], formula="candle polarity index misnamed RR", parameters={}, temporal="t", normalization=None, fallback=None, units="index_0_1", impl=["candle_commitment"], class_="MODEL_LOCAL_DUPLICATE", evidence=["F-048"])
  587|     add(id="Q-RR-FUSION-38", names=["CANONICAL_FEATURES"], source_fields=["pipeline"], formula="Mahalanobis 38-dim path historical", parameters={}, temporal="unknown train", normalization="model mean/cov", fallback="gaussian bypass F-044", units="vector", impl=["rr_fusion"], class_="UNKNOWN", evidence=["enabled:false", "F-044/045"])
  588|     add(id="Q-TRADENET", names=["CANONICAL_FEATURES"], source_fields=["pipeline intended"], formula="TradeNet fusion slot", parameters={}, temporal="unknown train", normalization=None, fallback=None, units="vector", impl=["tradenet"], class_="UNKNOWN", evidence=["F-005 unwired"])
  589|     add(id="Q-ZONE-MEMBER", names=["zone membership"], source_fields=["price geometry"], formula="zone_registry hard membership", parameters={}, temporal="t", normalization=None, fallback=None, units="score", impl=["feature_cluster_similarity"], class_="MODEL_LOCAL_DUPLICATE", evidence=["F-041"])
  590|     add(id="Q-SCORING-DISP", names=["disp_strength"], source_fields=["move", "atr"], formula="move/atr local in scoring paths", parameters={}, temporal="unknown", normalization=None, fallback=None, units="ratio", impl=["scoring_engine residual"], class_="UNKNOWN", evidence=["FC-0.5 residual UNKNOWN"])
  591|     add(id="Q-CRT-FEATURE-BUILDER", names=["body_ratio", "features"], source_fields=["OHLC"], formula="crt_feature_builder may recompute", parameters={}, temporal="unknown", normalization=None, fallback=None, units="mixed", impl=["crt_feature_builder.py"], class_="UNKNOWN", evidence=["git shows modified; call-site audit RUN1 partial"])
  592|     add(id="Q-DATASET-BUILDER", names=["CANONICAL_FEATURES"], source_fields=["trade_data"], formula="dataset_builder.build_feature_vector", parameters={"lambda_decay": 0.05}, temporal="trade-event", normalization=None, fallback=None, units="vector", impl=["dataset_builder", "LiveEngine.process"], class_="TRAINING_LOCAL_DUPLICATE", evidence=["live_engine uses dataset_builder"])
  593|     add(id="Q-RESEARCH-INDICATORS", names=["various"], source_fields=["OHLCV"], formula="src/research/indicators and hypotheses recompute", parameters={}, temporal="varies", normalization=None, fallback=None, units="mixed", impl=["src/research/*"], class_="RESEARCH_LOCAL_DUPLICATE", evidence=["research package independent of FeaturePipeline for many paths"])
  594|     add(id="Q-SECONDLOW", names=["secondlow detector geometry"], source_fields=["OHLCV"], formula="secondlow_v1 detector raw OHLCV", parameters={}, temporal="detector-defined", normalization=None, fallback=None, units="geometry", impl=["src/research/secondlow_v1"], class_="RESEARCH_LOCAL_DUPLICATE", evidence=["FC-0.5 NOT_APPLICABLE FeaturePipeline"])
  595|     add(id="Q-REGIME-LABELER", names=["RegimeLabeler S_t"], source_fields=["ATR/vol"], formula="macro vol tercile labeling for research", parameters={"tercile_window": 2000}, temporal="research batch", normalization=None, fallback=None, units="class", impl=["interpreters/regime", "regime_conditioning"], class_="RESEARCH_LOCAL_DUPLICATE", evidence=["F-030/F-043 separate from volatility_regime feature"])
  596|     add(id="Q-MARKOV-FORECAST", names=["MarkovRegimeForecaster"], source_fields=["S_t"], formula="trailing transition matrix P^H", parameters={"w_markov": 480, "h": 8}, temporal="research", normalization=None, fallback=None, units="prob", impl=["regime_observer"], class_="RESEARCH_LOCAL_DUPLICATE", evidence=["F-043"])
  597| 
  598|     # Normalize class key
  599|     for q in qs:
  600|         if "class_" in q:
  601|             q["class"] = q.pop("class_")
  602|     return qs

### scripts.analysis.phase1_run1_feature_truth:discover_producers_consumers  (scripts/analysis/phase1_run1_feature_truth.py:605-647)
  605| def discover_producers_consumers(scan_results: list[dict]) -> dict:
  606|     producers = []
  607|     consumers = []
  608| 
  609|     known_producers = [
  610|         {"path": "src/features/feature_pipeline.py", "role": "PRIMARY_BATCH_PRODUCER", "status": "REACHABLE"},
  611|         {"path": "src/features/candle_math.py", "role": "PRIMITIVE_MATH", "status": "REACHABLE"},
  612|         {"path": "src/features/derived_math.py", "role": "DERIVED_MATH", "status": "REACHABLE"},
  613|         {"path": "src/features/dataset_builder.py", "role": "TRADE_EVENT_VECTOR", "status": "REACHABLE"},
  614|         {"path": "src/features/crt_feature_builder.py", "role": "CRT_FEATURE_BUILDER", "status": "PARTIAL_UNKNOWN_CALLSITES"},
  615|         {"path": "src/config_layer/crt_engine_v2.py", "role": "CRT_STATE_CACHED_FEATURES", "status": "REACHABLE"},
  616|         {"path": "src/engines/ema_momentum_kernel.py", "role": "GAUSSIAN_LIVE_3", "status": "REACHABLE"},
  617|         {"path": "src/engines/feature_cluster_similarity.py", "role": "ZONE_SCORE", "status": "REACHABLE"},
  618|         {"path": "src/engines/candle_commitment.py", "role": "RR_POLARITY", "status": "REACHABLE"},
  619|         {"path": "src/runtime/backtest_v2.py", "role": "BACKTEST_PIPELINE_CONSUMER_PRODUCER", "status": "REACHABLE"},
  620|         {"path": "src/runtime/live_engine_hook.py", "role": "LIVE_HOOK", "status": "REACHABLE_PARITY_UNKNOWN"},
  621|         {"path": "src/engines/live_engine.py", "role": "LIVE_ENGINE", "status": "REACHABLE"},
  622|         {"path": "src/research/indicators.py", "role": "RESEARCH_INDICATORS", "status": "RESEARCH"},
  623|         {"path": "src/research/secondlow_v1", "role": "SECONDLOW", "status": "RESEARCH"},
  624|         {"path": "src/interpreters", "role": "REGIME_INTERPRETERS", "status": "RESEARCH"},
  625|     ]
  626|     known_consumers = [
  627|         {"path": "src/core/engine_runner.py", "role": "FUSION_ORCHESTRATOR", "status": "REACHABLE"},
  628|         {"path": "src/runtime/backtest_v2.py", "role": "BACKTEST", "status": "REACHABLE"},
  629|         {"path": "src/engines/crt_engine.py", "role": "CRT_SCORE_WRAPPER", "status": "REACHABLE"},
  630|         {"path": "src/engines/live_engine.py", "role": "BITNET_GATE_CONSUMER", "status": "REACHABLE_INACTIVE_BITNET"},
  631|         {"path": "src/features/feature_monitor.py", "role": "DRIFT_MONITOR", "status": "REACHABLE"},
  632|         {"path": "scripts/research/*", "role": "RESEARCH_SCRIPTS", "status": "MANY_PATHS"},
  633|         {"path": "models/*", "role": "TRAINED_ARTIFACTS", "status": "ARTIFACT_BINDING_UNKNOWN_RUN1"},
  634|     ]
  635| 
  636|     # Column write map from scans of high-value files
  637|     col_map = defaultdict(list)
  638|     for s in scan_results:
  639|         for c in s.get("columns") or []:
  640|             col_map[c["column"]].append({"file": s["file"], "lineno": c["lineno"]})
  641| 
  642|     return {
  643|         "known_producers": known_producers,
  644|         "known_consumers": known_consumers,
  645|         "column_write_sites": {k: v for k, v in sorted(col_map.items()) if k in FEATUREISH_NAMES or k in CANONICAL_FEATURES or k.startswith("last_swing") or k.startswith("disp") or k.startswith("retest") or k.startswith("volume") or k.startswith("swing") or k.startswith("liquidity") or k.startswith("macd") or k.startswith("ema") or k.startswith("atr") or k in ("body_ratio", "body_size", "wick_size", "volatility_regime", "session", "hour_of_day", "true_range")},
  646|         "n_featureish_column_keys": len(col_map),
  647|     }

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
add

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


============================== PACKET D-0154 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0154 (tier D) - root scripts.analysis.phase1_run1_feature_truth:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.analysis] (authority: CLAUDE.md 1.5 (lint is semantic), 6.1, 6.5; F-022, F-047, F-054)
  - Analysis scripts are observation tools: READ-ONLY with respect to src/, configs/production/ and registries unless they declare a --write/--write-stubs flag.
  - feature_math_lint / behavior_census / script_census / config_reachability are the repo lint family; their CLI flags map to the documented modes in CLAUDE.md 1.5 and 2 (e.g. script_census --write-stubs then seed_script_registry.py).
  - Findings-citing probes must read the corpus/artifact the finding names (F-067 probe: full XAUUSD corpus; F-072: FM-074 atr_absolute).
  - Feature-DAG certification state is an append-only ledger; reseeding it wipes certification rows (F-054).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> verify_legacy_baseline -> _git -> _now -> run_1b -> collect_search_roots -> scan_python_file -> _df_column_writes
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.phase1_run1_feature_truth:main  (scripts/analysis/phase1_run1_feature_truth.py:840-968)
  840| def main() -> int:
  841|     print("Phase 1A legacy baseline...")
  842|     baseline = verify_legacy_baseline()
  843|     (GOV / f"phase1_run1_legacy_baseline_verification-{DATE}.json").write_text(
  844|         json.dumps(baseline, indent=2, default=str) + "\n", encoding="utf-8"
  845|     )
  846|     (GOV / f"phase1_run1_legacy_baseline_verification-{DATE}.md").write_text(
  847|         f"# Phase 1A — Legacy Baseline Verification\n\n"
  848|         f"**LEGACY_BASELINE_STATUS** = `{baseline['LEGACY_BASELINE_STATUS']}`\n\n"
  849|         f"{baseline['note']}\n\n"
  850|         f"- commit: `{baseline['repository_commit']}`\n"
  851|         f"- worktree_dirty: {baseline['worktree_dirty']}\n"
  852|         f"- joint live: `{baseline['live_output_fingerprint']['joint_float32_sha256']}`\n"
  853|         f"- joint stored: `{baseline['stored_joint_float32_sha256']}`\n"
  854|         f"- fingerprint_reproducible: {baseline['fingerprint_reproducible']}\n"
  855|         f"- output_match: {json.dumps(baseline['output_match'], indent=2)}\n"
  856|         f"- divergences: {len(baseline['divergences'])}\n"
  857|         f"- prior FC artifacts preserved: true\n"
  858|         f"- production code modified by this run: false\n",
  859|         encoding="utf-8",
  860|     )
  861|     print("LEGACY_BASELINE_STATUS", baseline["LEGACY_BASELINE_STATUS"])
  862| 
  863|     print("Phase 1B universe discovery...")
  864|     universe, identity, collision, pc, coverage = run_1b()
  865| 
  866|     (GOV / f"phase1_run1_feature_universe_census-{DATE}.json").write_text(
  867|         json.dumps(universe, indent=2) + "\n", encoding="utf-8"
  868|     )
  869|     counts = universe["counts_by_class"]
  870|     (GOV / f"phase1_run1_feature_universe_census-{DATE}.md").write_text(
  871|         f"# Phase 1B — Feature Universe Census\n\n"
  872|         f"n_quantities = {universe['n_quantities']} "
  873|         f"(curated {universe['n_curated_semantic']} + AST extras {universe['n_ast_extra_columns']})\n\n"
  874|         f"## Counts by class\n\n```\n{json.dumps(counts, indent=2)}\n```\n\n"
  875|         f"FORMULA_COLLISION_EXHAUSTIVENESS_STATUS = "
  876|         f"{universe['FORMULA_COLLISION_EXHAUSTIVENESS_STATUS']}\n\n"
  877|         f"UNKNOWN ids: {len(universe['unknowns_explicit'])}\n\n"
  878|         f"Assumptions rejected: {universe['assumption_rejected']}\n",
  879|         encoding="utf-8",
  880|     )
  881|     (GOV / f"phase1_run1_formula_identity_census-{DATE}.json").write_text(
  882|         json.dumps(identity, indent=2) + "\n", encoding="utf-8"
  883|     )
  884|     (GOV / f"phase1_run1_formula_collision_report-{DATE}.json").write_text(
  885|         json.dumps(collision, indent=2) + "\n", encoding="utf-8"
  886|     )
  887|     (GOV / f"phase1_run1_feature_producer_consumer_graph-{DATE}.json").write_text(
  888|         json.dumps(pc, indent=2) + "\n", encoding="utf-8"
  889|     )
  890|     (GOV / f"phase1_run1_search_coverage-{DATE}.json").write_text(
  891|         json.dumps(coverage, indent=2) + "\n", encoding="utf-8"
  892|     )
  893| 
  894|     # RUN1 status
  895|     if baseline["LEGACY_BASELINE_STATUS"].startswith("BLOCKED"):
  896|         run_status = f"BLOCKED:{baseline['LEGACY_BASELINE_STATUS']}"
  897|     else:
  898|         run_status = "COMPLETE"
  899| 
  900|     manifest = {
  901|         "program": "PHASE1_CANONICAL_FEATURE_TRUTH_AND_MODEL_LINEAGE",
  902|         "run": 1,
  903|         "phases": ["1A", "1B"],
  904|         "PHASE1_RUN1_STATUS": run_status,
  905|         "generated_at_utc": _now(),
  906|         "repository_commit": baseline["repository_commit"],
  907|         "worktree_dirty": baseline["worktree_dirty"],
  908|         "LEGACY_BASELINE_STATUS": baseline["LEGACY_BASELINE_STATUS"],
  909|         "DISCOVERED_MATHEMATICAL_QUANTITIES": universe["n_quantities"],
  910|         "CANONICAL_CANDIDATES": counts.get("UNIQUE_CANONICAL_CANDIDATE", 0),
  911|         "INTENTIONAL_ALIASES": counts.get("INTENTIONAL_ALIAS", 0),
  912|         "UNINTENTIONAL_ALIASES": counts.get("UNINTENTIONAL_ALIAS", 0),
  913|         "FORMULA_COLLISIONS": counts.get("FORMULA_COLLISION", 0),
  914|         "TEMPORAL_SEMANTIC_COLLISIONS": counts.get("TEMPORAL_SEMANTIC_COLLISION", 0),
  915|         "NORMALIZATION_COLLISIONS": counts.get("NORMALIZATION_COLLISION", 0),
  916|         "FALLBACK_COLLISIONS": counts.get("FALLBACK_COLLISION", 0),
  917|         "CONFIG_DEPENDENT_IDENTITIES": counts.get("CONFIG_DEPENDENT_IDENTITY", 0),
  918|         "MODEL_LOCAL_DUPLICATES": counts.get("MODEL_LOCAL_DUPLICATE", 0),
  919|         "RESEARCH_LOCAL_DUPLICATES": counts.get("RESEARCH_LOCAL_DUPLICATE", 0),
  920|         "TRAINING_LOCAL_DUPLICATES": counts.get("TRAINING_LOCAL_DUPLICATE", 0),
  921|         "LIVE_LOCAL_DUPLICATES": counts.get("LIVE_LOCAL_DUPLICATE", 0),
  922|         "UNKNOWN_IDENTITIES": counts.get("UNKNOWN", 0),
  923|         "FEATURE_PRODUCING_PATHS_DISCOVERED": pc["counts"][
  924|             "FEATURE_PRODUCING_PATHS_DISCOVERED"
  925|         ],
  926|         "FEATURE_CONSUMING_PATHS_DISCOVERED": pc["counts"][
  927|             "FEATURE_CONSUMING_PATHS_DISCOVERED"
  928|         ],
  929|         "UNRESOLVED_DYNAMIC_PATHS": pc["counts"]["UNRESOLVED_DYNAMIC_PATHS"],
  930|         "FORMULA_COLLISION_EXHAUSTIVENESS_STATUS": "UNPROVEN",
  931|         "production_feature_code_changed": False,
  932|         "model_enablement_changed": False,
  933|         "model_artifacts_changed": False,
  934|         "model_training_lineage_started": False,
  935|         "run2_authorized": False,
  936|         "prior_fc_artifacts_preserved": True,
  937|         "artifacts": [
  938|             f"docs/governance/phase1_run1_legacy_baseline_verification-{DATE}.json",
  939|             f"docs/governance/phase1_run1_legacy_baseline_verification-{DATE}.md",
  940|             f"docs/governance/phase1_run1_feature_universe_census-{DATE}.json",
  941|             f"docs/governance/phase1_run1_feature_universe_census-{DATE}.md",
  942|             f"docs/governance/phase1_run1_formula_identity_census-{DATE}.json",
  943|             f"docs/governance/phase1_run1_formula_collision_report-{DATE}.json",
  944|             f"docs/governance/phase1_run1_feature_producer_consumer_graph-{DATE}.json",
  945|             f"docs/governance/phase1_run1_search_coverage-{DATE}.json",
  946|             f"docs/governance/phase1_run1_manifest-{DATE}.json",
  947|             "scripts/analysis/phase1_run1_feature_truth.py",
  948|             "tests/test_phase1_run1_legacy_baseline.py",
  949|         ],
  950|         "evidence_inputs_not_authority": [
  951|             "FC-0 / FC-0.5 artifacts",
  952|             "historical F-xxx",
  953|             "FeatureContract v1 statuses",
  954|         ],
  955|         "ECONOMIC_CLAIMS_ALLOWED": False,
  956|     }
  957|     (GOV / f"phase1_run1_manifest-{DATE}.json").write_text(
  958|         json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
  959|     )
  960| 
  961|     print(json.dumps({k: manifest[k] for k in (
  962|         "PHASE1_RUN1_STATUS",
  963|         "LEGACY_BASELINE_STATUS",
  964|         "DISCOVERED_MATHEMATICAL_QUANTITIES",
  965|         "UNKNOWN_IDENTITIES",
  966|         "FORMULA_COLLISION_EXHAUSTIVENESS_STATUS",
  967|     )}, indent=2))
  968|     return 0 if run_status == "COMPLETE" else 1

### scripts.analysis.phase1_run1_feature_truth:verify_legacy_baseline  (scripts/analysis/phase1_run1_feature_truth.py:103-284)
  103| def verify_legacy_baseline() -> dict[str, Any]:
  104|     require_phase1_frozen_candidate(repo_root=ROOT)
  105|     for k in ("TRUST_SWING_CAUSAL", "TRUST_VOLREGIME_CAUSAL"):
  106|         os.environ.pop(k, None)
  107| 
  108|     commit, dirty = _git()
  109|     leg = json.loads(LEGACY_SEM.read_text(encoding="utf-8"))
  110|     stored_fp = json.loads(LEGACY_FP.read_text(encoding="utf-8"))
  111| 
  112|     impl_now = {}
  113|     impl_match = {}
  114|     for p in IMPL_PATHS:
  115|         path = ROOT / p
  116|         if not path.is_file():
  117|             impl_now[p] = None
  118|             impl_match[p] = False
  119|             continue
  120|         rec = {"sha256": _sha(path), "size_bytes": path.stat().st_size}
  121|         impl_now[p] = rec
  122|         frozen = (leg.get("implementation_hashes") or {}).get(p) or (
  123|             stored_fp.get("implementation_hashes") or {}
  124|         ).get(p)
  125|         impl_match[p] = bool(frozen and frozen.get("sha256") == rec["sha256"])
  126| 
  127|     # Live fingerprint
  128|     path = ROOT / PHASE1_PHYSICAL_PATH
  129|     df = pd.read_csv(path)
  130|     df.columns = [c.strip().lower() for c in df.columns]
  131|     pipe = FeaturePipeline(df)
  132|     enriched, vectors = pipe.run()
  133|     mat = enriched[list(CANONICAL_FEATURES)].astype(np.float32).to_numpy()
  134|     joint = hashlib.sha256(mat.tobytes(order="C")).hexdigest()
  135|     col_hashes = {
  136|         name: hashlib.sha256(mat[:, i].tobytes(order="C")).hexdigest()
  137|         for i, name in enumerate(CANONICAL_FEATURES)
  138|     }
  139|     ts = pd.to_datetime(enriched["timestamp"])
  140|     live_fp = {
  141|         "rows_after_finalize": int(len(enriched)),
  142|         "vector_rows": int(len(vectors)),
  143|         "first_timestamp": str(ts.iloc[0]),
  144|         "last_timestamp": str(ts.iloc[-1]),
  145|         "feature_order": list(CANONICAL_FEATURES),
  146|         "n_features": len(CANONICAL_FEATURES),
  147|         "joint_float32_sha256": joint,
  148|         "per_column_float32_sha256": col_hashes,
  149|         "dtype": "float32",
  150|     }
  151| 
  152|     stored_out = stored_fp["output"]
  153|     output_match = {
  154|         "joint_float32_sha256": joint == stored_out["joint_float32_sha256"],
  155|         "rows_after_finalize": live_fp["rows_after_finalize"]
  156|         == stored_out["rows_after_finalize"],
  157|         "feature_order": list(CANONICAL_FEATURES) == list(stored_out["feature_order"]),
  158|         "per_column_float32_sha256": col_hashes
  159|         == stored_out["per_column_float32_sha256"],
  160|         "n_features": len(CANONICAL_FEATURES) == stored_out["n_features"],
  161|     }
  162|     fingerprint_reproducible = all(output_match.values())
  163| 
  164|     divergences = []
  165|     if not fingerprint_reproducible:
  166|         for k, ok in output_match.items():
  167|             if not ok:
  168|                 divergences.append(
  169|                     {
  170|                         "kind": "OUTPUT_FINGERPRINT_MISMATCH",
  171|                         "field": k,
  172|                         "stored": stored_out.get(k)
  173|                         if k != "per_column_float32_sha256"
  174|                         else "see stored file",
  175|                         "live": live_fp.get(k)
  176|                         if k != "per_column_float32_sha256"
  177|                         else "see live recomputation",
  178|                     }
  179|                 )
  180|     for p, ok in impl_match.items():
  181|         if not ok and p in (leg.get("implementation_hashes") or {}):
  182|             divergences.append(
  183|                 {
  184|                     "kind": "IMPLEMENTATION_HASH_DRIFT",
  185|                     "path": p,
  186|                     "frozen_sha256": leg["implementation_hashes"][p]["sha256"],
  187|                     "current_sha256": (impl_now.get(p) or {}).get("sha256"),
  188|                     "note": "code hash drifted; output may still match if change is non-semantic",
  189|                 }
  190|             )
  191|         elif not ok and p not in (leg.get("implementation_hashes") or {}):
  192|             divergences.append(
  193|                 {
  194|                     "kind": "IMPLEMENTATION_HASH_NOT_IN_LEGACY_FREEZE",
  195|                     "path": p,
  196|                     "current_sha256": (impl_now.get(p) or {}).get("sha256"),
  197|                 }
  198|             )
  199| 
  200|     # Known defects from prior evidence (descriptive — not automatic closure)
  201|     known_defects = {
  202|         "PIT": [
  203|             "centered swing center=True publishes at t with future k (PASS-A / FC-0.5)",
  204|             "12-feature transitive LEAKING swing closure (FC-0.5 graph; re-verify in 1C)",
  205|         ],
  206|         "formula_collisions": [
  207|             "volume vs T-003 high-low proxy same column",
  208|             "disp_strength FM-020 vs displacement_atr_ratio FM-028",
  209|             "retest_depth FM-021 vs displacement_retrace FM-027",
  210|         ],
  211|         "semantic_substitutions": [
  212|             "T-003 may rewrite volume under same name",
  213|             "BitNet alias map CRT FM into pipeline names when use_bitnet",
  214|         ],
  215|         "batch_runtime": [
  216|             "volatility_regime global full-batch rank (GLOBAL_FIT)",
  217|             "live_engine_hook batch/live parity BLOCKED_PENDING_EVIDENCE (FC-0.5)",
  218|         ],
  219|         "config_dependent": [
  220|             "TRUST_SWING_CAUSAL env",
  221|             "TRUST_VOLREGIME_CAUSAL env (expanding|rolling)",
  222|         ],
  223|     }
  224| 
  225|     if fingerprint_reproducible:
  226|         status = "VERIFIED_REPRODUCIBLE"
  227|         # Note implementation drift separately — does not demote output reproducibility
  228|         if any(d["kind"] == "IMPLEMENTATION_HASH_DRIFT" for d in divergences):
  229|             status = "VERIFIED_REPRODUCIBLE"
  230|             note = (
  231|                 "Output fingerprint byte-identical to freeze despite implementation "
  232|                 "hash drift on tracked paths — treat drift as evidence for RUN 2, "
  233|                 "not automatic invalidation of LEGACY freeze reproducibility."
  234|             )
  235|         else:
  236|             note = "Output fingerprint and core freeze hashes align."
  237|     else:
  238|         status = "BLOCKED:OUTPUT_FINGERPRINT_NOT_REPRODUCIBLE"
  239|         note = "Live FeaturePipeline output diverges from frozen fingerprint."
  240| 
  241|     return {
  242|         "_doc": "Phase 1A legacy baseline verification. Not VALIDATED/APPROVED/AUTHORITATIVE.",
  243|         "generated_at_utc": _now(),
  244|         "LEGACY_BASELINE_STATUS": status,
  245|         "note": note,
  246|         "repository_commit": commit,
  247|         "worktree_dirty": dirty,
  248|         "legacy_freeze_ref": str(LEGACY_SEM.relative_to(ROOT)).replace("\\", "/"),
  249|         "legacy_fingerprint_ref": str(LEGACY_FP.relative_to(ROOT)).replace("\\", "/"),
  250|         "legacy_freeze_commit": leg.get("repository_commit"),
  251|         "corpus_binding": {
  252|             "path": PHASE1_PHYSICAL_PATH.as_posix(),
  253|             "sha256": PHASE1_SHA256,
  254|             "rows": PHASE1_ROWS,
  255|             "status": PHASE1_STATUS,
  256|             "require_phase1_frozen_candidate": "PASS",
  257|         },
  258|         "active_semantic_flags_at_run": {
  259|             "TRUST_SWING_CAUSAL": "",
  260|             "TRUST_VOLREGIME_CAUSAL": "",
  261|         },
  262|         "schema_hash_md5": SCHEMA_HASH,
  263|         "feature_order_hash": FEATURE_ORDER_HASH,
  264|         "swing_window": SWING_WINDOW,
  265|         "implementation_hashes_current": impl_now,
  266|         "implementation_hash_match_to_legacy_freeze": impl_match,
  267|         "live_output_fingerprint": live_fp,
  268|         "stored_joint_float32_sha256": stored_out["joint_float32_sha256"],
  269|         "output_match": output_match,
  270|         "fingerprint_reproducible": fingerprint_reproducible,
  271|         "divergences": divergences,
  272|         "known_defects_from_prior_evidence": known_defects,
  273|         "warmup_behavior": "ATR-gated features NaN during 14-bar warmup; finalize drops NaN rows",
  274|         "missing_value_behavior": "finalize NaN drop; retest_depth 0.0 if no retest",
  275|         "fallback_behavior": "implementation-defined per column; T-003 volume rewrite",
  276|         "dtype": "float32 vector",
  277|         "row_population": {
  278|             "input_rows": PHASE1_ROWS,
  279|             "output_rows": live_fp["rows_after_finalize"],
  280|             "dropped": PHASE1_ROWS - live_fp["rows_after_finalize"],
  281|         },
  282|         "prior_fc_artifacts_preserved": True,
  283|         "production_feature_code_modified_by_this_script": False,
  284|     }

### scripts.analysis.phase1_run1_feature_truth:_git  (scripts/analysis/phase1_run1_feature_truth.py:85-97)
   85| def _git() -> tuple[str, bool]:
   86|     try:
   87|         commit = subprocess.check_output(
   88|             ["git", "rev-parse", "HEAD"], text=True, cwd=ROOT
   89|         ).strip()
   90|         dirty = bool(
   91|             subprocess.check_output(
   92|                 ["git", "status", "--porcelain"], text=True, cwd=ROOT
   93|             ).strip()
   94|         )
   95|         return commit, dirty
   96|     except Exception:
   97|         return "UNKNOWN", True

### scripts.analysis.phase1_run1_feature_truth:run_1b  (scripts/analysis/phase1_run1_feature_truth.py:650-837)
  650| def run_1b() -> tuple[dict, dict, dict, dict, dict]:
  651|     roots = collect_search_roots()
  652|     coverage = {
  653|         "_doc": "Phase 1B search coverage. Numerators/denominators explicit. Shallow hits ≠ semantic coverage.",
  654|         "generated_at_utc": _now(),
  655|         "directories": {},
  656|         "methods": [
  657|             "AST FunctionDef + df['col'] assignment scan",
  658|             "hand-curated semantic quantity table from executable authorities",
  659|             "prior FC-0/FC-0.5 evidence cross-walk",
  660|             "import/path inventory of producers/consumers",
  661|             "FEATUREISH name set intersection",
  662|         ],
  663|         "excluded": [
  664|             {"path": "venv/", "reason": "third-party"},
  665|             {"path": "data/", "reason": "corpus only via phase1 bind"},
  666|             {"path": "**/__pycache__/**", "reason": "bytecode"},
  667|         ],
  668|         "limitations": [
  669|             "Not every scripts/research file executed at runtime",
  670|             "Dynamic getattr/config-selected paths may be undercounted",
  671|             "Historical git revisions of training code not fully recovered (deferred to RUN 6 for models)",
  672|             "Text featureish hits are discovery signals, not semantic proof",
  673|         ],
  674|     }
  675|     scan_results = []
  676|     total_py = 0
  677|     scanned_py = 0
  678|     for root_name, files in roots.items():
  679|         total_py += len(files)
  680|         # Cap deep trees for determinism/time: always fully scan features/engines/config_layer/core/runtime
  681|         full = root_name in (
  682|             "src/features",
  683|             "src/engines",
  684|             "src/config_layer",
  685|             "src/core",
  686|             "src/runtime",
  687|         )
  688|         sample = files if full else files[:80]
  689|         coverage["directories"][root_name] = {
  690|             "py_files_found": len(files),
  691|             "py_files_ast_scanned": len(sample),
  692|             "scan_mode": "full" if full else "capped_80",
  693|             "numerator_scanned": len(sample),
  694|             "denominator_found": len(files),
  695|         }
  696|         for p in sample:
  697|             rel = p.relative_to(ROOT).as_posix()
  698|             scan_results.append(scan_python_file(rel))
  699|             scanned_py += 1
  700| 
  701|     coverage["totals"] = {
  702|         "py_files_found_sum": total_py,
  703|         "py_files_ast_scanned_sum": scanned_py,
  704|         "definition": "found = rglob *.py under listed roots excluding __pycache__; scanned = AST-parsed subset",
  705|     }
  706| 
  707|     quantities = build_quantities_from_authorities()
  708|     by_class = defaultdict(int)
  709|     for q in quantities:
  710|         by_class[q["class"]] += 1
  711| 
  712|     # Extra columns discovered via AST not in curated list
  713|     known_names = set()
  714|     for q in quantities:
  715|         known_names.update(q.get("names") or [])
  716|     discovered_cols = set()
  717|     for s in scan_results:
  718|         for c in s.get("columns") or []:
  719|             discovered_cols.add(c["column"])
  720|     extra_cols = sorted(
  721|         c
  722|         for c in discovered_cols
  723|         if c not in known_names
  724|         and not c.startswith("_")
  725|         and len(c) < 40
  726|     )
  727| 
  728|     # Mark extras as UNKNOWN pending adjudication (honest — not silent drop)
  729|     extra_records = []
  730|     for col in extra_cols[:80]:
  731|         # skip pure OHLCV intermediates already known
  732|         extra_records.append(
  733|             {
  734|                 "id": f"Q-AST-COL-{col}",
  735|                 "names": [col],
  736|                 "source_fields": ["UNKNOWN"],
  737|                 "formula": "UNKNOWN — column assignment discovered via AST; not yet formula-bound",
  738|                 "parameters": {},
  739|                 "temporal": "UNKNOWN",
  740|                 "normalization": None,
  741|                 "fallback": None,
  742|                 "units": "UNKNOWN",
  743|                 "impl": [
  744|                     f"{s['file']}:{h['lineno']}"
  745|                     for s in scan_results
  746|                     for h in (s.get("columns") or [])
  747|                     if h.get("column") == col
  748|                 ][:5],
  749|                 "class": "UNKNOWN",
  750|                 "evidence": ["AST df column write"],
  751|             }
  752|         )
  753|         by_class["UNKNOWN"] += 1
  754| 
  755|     all_q = quantities + extra_records
  756| 
  757|     universe = {
  758|         "_doc": "Phase 1B feature universe census. COMPLETE search package ≠ closed universe.",
  759|         "generated_at_utc": _now(),
  760|         "n_quantities": len(all_q),
  761|         "n_curated_semantic": len(quantities),
  762|         "n_ast_extra_columns": len(extra_records),
  763|         "counts_by_class": dict(by_class),
  764|         "quantities": all_q,
  765|         "canonical_vector_names": list(CANONICAL_FEATURES),
  766|         "canonical_vector_dim": len(CANONICAL_FEATURES),
  767|         "feature_contract_v1_entries": 41,  # prior FC-0; not assumed complete
  768|         "assumption_rejected": [
  769|             "38 features is complete universe",
  770|             "41 FeatureContract entries is complete universe",
  771|             "FC-0.5 collision exhaustiveness",
  772|         ],
  773|         "FORMULA_COLLISION_EXHAUSTIVENESS_STATUS": "UNPROVEN",
  774|         "unknowns_explicit": [
  775|             q["id"] for q in all_q if q["class"] == "UNKNOWN"
  776|         ],
  777|         "prior_evidence_refs": [
  778|             "docs/governance/legacy_feature_semantics_v1-2026-07-10.json",
  779|             "docs/governance/feature_contract_v1-2026-07-10.json",
  780|             "docs/governance/feature_formula_identity_census_fc05-2026-07-10.json",
  781|             "docs/governance/feature_dependency_graph_fc05-2026-07-10.json",
  782|             "docs/governance/feature_semantic_adjudication_pass_a-2026-07-10.json",
  783|         ],
  784|     }
  785| 
  786|     collision_report = {
  787|         "_doc": "Phase 1B formula collision report (discovery, not closure).",
  788|         "generated_at_utc": _now(),
  789|         "KNOWN_FAMILIES": [
  790|             "volume tick vs T-003 proxy same name",
  791|             "FM-020 vs FM-028 name collision",
  792|             "FM-021 vs FM-027 name collision",
  793|             "swing center vs causal-env",
  794|             "volatility_regime global vs expanding vs rolling",
  795|             "body_ratio canonical vs live non-canonical",
  796|         ],
  797|         "FORMULA_COLLISION_EXHAUSTIVENESS_STATUS": "UNPROVEN",
  798|         "counts": dict(by_class),
  799|         "collision_class_ids": [
  800|             q["id"] for q in all_q if q["class"] == "FORMULA_COLLISION"
  801|         ],
  802|         "temporal_collision_ids": [
  803|             q["id"] for q in all_q if q["class"] == "TEMPORAL_SEMANTIC_COLLISION"
  804|         ],
  805|         "unknown_ids": [q["id"] for q in all_q if q["class"] == "UNKNOWN"],
  806|         "note": "UNKNOWNs are explicit, not silent. RUN 1 does not force resolve to canonical.",
  807|     }
  808| 
  809|     pc_graph = discover_producers_consumers(scan_results)
  810|     pc_graph["_doc"] = "Phase 1B producer/consumer graph (discovery)."
  811|     pc_graph["generated_at_utc"] = _now()
  812|     pc_graph["unresolved_dynamic_paths"] = [
  813|         "optional imports in live_engine_hook",
  814|         "config-driven strategy modules",
  815|         "getattr/feature dict consumers without schema verify",
  816|         "historical training scripts not bit-identical to HEAD",
  817|         "BitNet feature map only if use_bitnet true",
  818|     ]
  819|     pc_graph["counts"] = {
  820|         "FEATURE_PRODUCING_PATHS_DISCOVERED": len(pc_graph["known_producers"]),
  821|         "FEATURE_CONSUMING_PATHS_DISCOVERED": len(pc_graph["known_consumers"]),
  822|         "UNRESOLVED_DYNAMIC_PATHS": len(pc_graph["unresolved_dynamic_paths"]),
  823|         "column_keys_tracked": len(pc_graph["column_write_sites"]),
  824|     }
  825| 
  826|     identity_census = {
  827|         "_doc": "Phase 1B formula identity census (extends FC-0.5; does not claim exhaustiveness).",
  828|         "generated_at_utc": _now(),
  829|         "quantities": all_q,
  830|         "counts": dict(by_class),
  831|         "n_quantities": len(all_q),
  832|         "KNOWN_COLLISIONS_IDENTIFIED": True,
  833|         "ALL_COLLISIONS_EXHAUSTED": "unproven",
  834|         "FORMULA_COLLISION_EXHAUSTIVENESS_STATUS": "UNPROVEN",
  835|     }
  836| 
  837|     return universe, identity_census, collision_report, pc_graph, coverage

### scripts.analysis.phase1_run1_feature_truth:collect_search_roots  (scripts/analysis/phase1_run1_feature_truth.py:362-386)
  362| def collect_search_roots() -> dict[str, list[Path]]:
  363|     roots = {
  364|         "src/features": list((ROOT / "src" / "features").rglob("*.py")),
  365|         "src/engines": list((ROOT / "src" / "engines").rglob("*.py"))
  366|         if (ROOT / "src" / "engines").exists()
  367|         else [],
  368|         "src/config_layer": list((ROOT / "src" / "config_layer").rglob("*.py")),
  369|         "src/core": list((ROOT / "src" / "core").rglob("*.py")),
  370|         "src/runtime": list((ROOT / "src" / "runtime").rglob("*.py")),
  371|         "src/research": list((ROOT / "src" / "research").rglob("*.py"))
  372|         if (ROOT / "src" / "research").exists()
  373|         else [],
  374|         "src/interpreters": list((ROOT / "src" / "interpreters").rglob("*.py"))
  375|         if (ROOT / "src" / "interpreters").exists()
  376|         else [],
  377|         "scripts/research": list((ROOT / "scripts" / "research").rglob("*.py"))
  378|         if (ROOT / "scripts" / "research").exists()
  379|         else [],
  380|         "scripts/analysis": list((ROOT / "scripts" / "analysis").rglob("*.py")),
  381|         "tests": list((ROOT / "tests").rglob("*.py")),
  382|     }
  383|     # filter pycache
  384|     for k in roots:
  385|         roots[k] = [p for p in roots[k] if "__pycache__" not in p.parts and p.is_file()]
  386|     return roots

### scripts.analysis.phase1_run1_feature_truth:scan_python_file  (scripts/analysis/phase1_run1_feature_truth.py:335-359)
  335| def scan_python_file(rel: str) -> dict:
  336|     path = ROOT / rel
  337|     text = path.read_text(encoding="utf-8", errors="replace")
  338|     try:
  339|         tree = ast.parse(text)
  340|     except SyntaxError as e:
  341|         return {"file": rel, "error": str(e), "columns": [], "functions": [], "featureish": []}
  342|     cols = _df_column_writes(tree)
  343|     funcs = _function_defs(tree, rel)
  344|     # featureish string literals and names
  345|     featureish = []
  346|     for n in ast.walk(tree):
  347|         if isinstance(n, ast.Constant) and isinstance(n.value, str):
  348|             if n.value in FEATUREISH_NAMES or n.value in CANONICAL_FEATURES:
  349|                 featureish.append({"kind": "str", "name": n.value, "lineno": getattr(n, "lineno", None)})
  350|         if isinstance(n, ast.Name) and n.id in FEATUREISH_NAMES:
  351|             featureish.append({"kind": "name", "name": n.id, "lineno": getattr(n, "lineno", None)})
  352|     return {
  353|         "file": rel,
  354|         "columns": cols,
  355|         "functions": [f for f in funcs if not f["is_private"] or f["function"] in FEATUREISH_NAMES],
  356|         "n_functions_all": len(funcs),
  357|         "featureish_hits": featureish[:200],
  358|         "n_featureish": len(featureish),
  359|     }

### scripts.analysis.phase1_run1_feature_truth:_df_column_writes  (scripts/analysis/phase1_run1_feature_truth.py:302-317)
  302| def _df_column_writes(tree: ast.AST) -> list[dict]:
  303|     """Detect df['col'] = ... and self.df['col'] = ... patterns."""
  304|     hits = []
  305|     for n in ast.walk(tree):
  306|         if not isinstance(n, ast.Assign):
  307|             continue
  308|         for t in n.targets:
  309|             if isinstance(t, ast.Subscript):
  310|                 # value['key']
  311|                 sl = t.slice
  312|                 key = None
  313|                 if isinstance(sl, ast.Constant) and isinstance(sl.value, str):
  314|                     key = sl.value
  315|                 if key:
  316|                     hits.append({"column": key, "lineno": n.lineno})
  317|     return hits
STUBS (callees outside this flow - signature + first docstring line only)
- data_ingestion.xauusd_phase1_candidate:require_phase1_frozen_candidate  src/data_ingestion/xauusd_phase1_candidate.py:179  `def require_phase1_frozen_candidate(`  - Load + verify; return binding. Fail closed on any drift.
- research.provenance:sha256_file  src/research/provenance.py:171  `def sha256_file(path: str | PathLike) -> str:`  - Streaming SHA-256 hex digest of a file (1 MiB chunks; corpora are large).
- features.feature_pipeline:FeaturePipeline.__init__  src/features/feature_pipeline.py:443  `def __init__(`
- scripts.analysis.phase1_run1_feature_truth:build_quantities_from_authorities  scripts/analysis/phase1_run1_feature_truth.py:389  `def build_quantities_from_authorities() -> list[dict]:`  - Hand-curated + code-backed quantity records (semantic, not text-hit).
- scripts.analysis.phase1_run1_feature_truth:discover_producers_consumers  scripts/analysis/phase1_run1_feature_truth.py:605  `def discover_producers_consumers(scan_results: list[dict]) -> dict:`
- scripts.analysis.phase1_run1_feature_truth:_function_defs  scripts/analysis/phase1_run1_feature_truth.py:320  `def _function_defs(tree: ast.AST, rel: str) -> list[dict]:`
TRIVIAL (omitted, <= 4 lines): _now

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

