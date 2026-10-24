EPIC-86 TIER D batch 68 (wave D2): 9 flows, ~1463 lines.
TIER D SCOPE: these are thin script wrappers. Review ONLY argv -> call meaning: wrong default, wrong path, wrong unit passed, wrong function called, silent swallow. Do NOT review the internals of callee functions outside the code shown. Reply per flow with the table, then 'Need to see'. Do not re-report KNOWN items.


============================== PACKET D-0126 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0126 (tier D) - root scripts.analysis.ledger_parity:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> run_parity_check -> _run_arm
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.ledger_parity:main  (scripts/analysis/ledger_parity.py:82-97)
   82| def main() -> int:
   83|     ap = argparse.ArgumentParser(description="F-057 ledger parity gate: CLI-equivalent vs programmatic BacktestRunner")
   84|     ap.add_argument("--csv", required=True)
   85|     ap.add_argument("--instrument", required=True)
   86|     ap.add_argument("--pip-size", type=float, default=0.01)
   87|     ap.add_argument("--check", action="store_true", help="exit 1 on divergence (CI mode)")
   88|     args = ap.parse_args()
   89| 
   90|     ok, diff = run_parity_check(args.csv, args.instrument, args.pip_size)
   91|     if ok:
   92|         print(f"PASS — {args.instrument}: governed and programmatic ledgers are identical.")
   93|         return 0
   94| 
   95|     print(f"FAIL — {args.instrument}: ledgers diverge on {len(diff)} field(s):")
   96|     print(json.dumps(diff, indent=2, default=str))
   97|     return 1 if args.check else 0

### scripts.analysis.ledger_parity:run_parity_check  (scripts/analysis/ledger_parity.py:63-79)
   63| def run_parity_check(csv_path: str, instrument: str, pip_size: float = 0.01) -> tuple[bool, dict]:
   64|     governed = _run_arm(csv_path, instrument, pip_size, explicit_crt_config=True)
   65|     programmatic = _run_arm(csv_path, instrument, pip_size, explicit_crt_config=False)
   66| 
   67|     for k in _IGNORE_KEYS:
   68|         governed.pop(k, None)
   69|         programmatic.pop(k, None)
   70| 
   71|     ok = governed == programmatic
   72|     diff = {}
   73|     if not ok:
   74|         keys = set(governed) | set(programmatic)
   75|         for k in sorted(keys):
   76|             gv, pv = governed.get(k, "<missing>"), programmatic.get(k, "<missing>")
   77|             if gv != pv:
   78|                 diff[k] = {"governed": gv, "programmatic": pv}
   79|     return ok, diff

### scripts.analysis.ledger_parity:_run_arm  (scripts/analysis/ledger_parity.py:46-60)
   46| def _run_arm(csv_path: str, instrument: str, pip_size: float, explicit_crt_config: bool) -> dict:
   47|     from config_layer.production_config import load_prod_config_from_registry, PROD_VERSION
   48|     from runtime.backtest_v2 import BacktestConfig, BacktestRunner, CandleLoader
   49| 
   50|     crt_cfg = load_prod_config_from_registry(PROD_VERSION, instrument) if explicit_crt_config else None
   51|     cfg = BacktestConfig.from_prod_config(
   52|         instrument=instrument, pip_size=pip_size, crt_config=crt_cfg,
   53|         scorer_mode="calibrated",
   54|         allow_router_crt_config=False,
   55|         strategy_id="",
   56|     )
   57|     loader = CandleLoader(csv_path, instrument)
   58|     runner = BacktestRunner(cfg, csv_path=csv_path)
   59|     metrics = runner.run(loader.stream(), loader.count(), output_dir=str(_ROOT / "results" / "_ledger_parity_tmp"))
   60|     return metrics.to_dict() if hasattr(metrics, "to_dict") else metrics
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.production_config:load_prod_config_from_registry  src/config_layer/production_config.py:337  `def load_prod_config_from_registry(`  - Load a versioned config from the production registry and build a CRTConfig.
- runtime.backtest_v2:CandleLoader.__init__  src/runtime/backtest_v2.py:998  `def __init__(self, filepath: str, instrument: str = "UNKNOWN"):`
- runtime.backtest_v2:BacktestRunner.__init__  src/runtime/backtest_v2.py:2388  `def __init__(self, bt_config: BacktestConfig, csv_path: str = None,`  - skip_features=True  — REFUSED since EPIC-84 A3b: the CRT engine reads three canonical

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.from_prod_config[33], ?.stream[2]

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


============================== PACKET D-0129 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0129 (tier D) - root scripts.analysis.market_language_census:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> run -> _load_yaml -> census_s1 -> _rel -> census_s2 -> _feature_enum_states -> census_s4
- Called from: scripts.analysis.market_language_census:census_s5, scripts.analysis.market_language_census:census_s8

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.market_language_census:main  (scripts/analysis/market_language_census.py:530-546)
  530| def main() -> int:
  531|     ap = argparse.ArgumentParser(description="Deterministic market-language census")
  532|     ap.add_argument("--json", default=str(_ROOT / "docs" / "research-readiness" /
  533|                                           "market_language_census_report.json"))
  534|     ap.add_argument("--md", default=str(_ROOT / "docs" / "research-readiness" /
  535|                                         "market_language_census_report.md"))
  536|     args = ap.parse_args()
  537|     res = run()
  538|     jp = Path(args.json); mp = Path(args.md)
  539|     jp.parent.mkdir(parents=True, exist_ok=True)
  540|     jp.write_text(json.dumps(res, indent=2), encoding="utf-8")
  541|     mp.write_text(_render_md(res), encoding="utf-8")
  542|     print("market_language_census OK")
  543|     print("  ->", jp)
  544|     print("  ->", mp)
  545|     print(_summary(res))
  546|     return 0

### scripts.analysis.market_language_census:run  (scripts/analysis/market_language_census.py:425-455)
  425| def run() -> dict:
  426|     ont = _load_yaml(ONTOLOGY)
  427|     crt_states = _load_yaml(CRT_STATES)
  428|     crt_id = _load_yaml(CRT_IDENTITY)
  429|     shapes = _load_yaml(SHAPES)
  430|     shape_list = [s for s in (shapes.get("shapes") or []) if isinstance(s, dict)]
  431| 
  432|     s1 = census_s1(ont)
  433|     s2 = census_s2(ont, crt_states, crt_id)
  434|     s3 = census_s3(crt_id, s2["vocabularies"]["feature_enum"]["rows"])
  435|     s4 = census_s4()
  436|     s5 = census_s5(ont, crt_states, shapes, s1)
  437|     sections = {"s1": s1, "s2": s2, "s3": s3, "s4": s4, "s5": s5}
  438|     s6 = census_s6(sections, shape_list)
  439|     s7 = census_s7(ont, s2["vocabularies"]["feature_enum"]["rows"], shapes, s1)
  440|     s8 = census_s8(sections, shape_list)
  441|     return {
  442|         "generated_at": datetime.now(timezone.utc).isoformat(),
  443|         "census": "market_language",
  444|         "version": "1.0",
  445|         "authority_files": [_rel(ONTOLOGY), _rel(CRT_STATES), _rel(CRT_IDENTITY),
  446|                             _rel(SHAPES), _rel(FEATURE_SCHEMA_PY)],
  447|         "S1_feature_schema": s1,
  448|         "S2_state_schema": s2,
  449|         "S3_hierarchical_state_tree": s3,
  450|         "S4_trade_schema": s4,
  451|         "S5_traceable_ontology": s5,
  452|         "S6_duplicates_overlaps": s6,
  453|         "S7_orphans": s7,
  454|         "S8_canonical_vocabulary": s8,
  455|     }

### scripts.analysis.market_language_census:census_s1  (scripts/analysis/market_language_census.py:90-135)
   90| def census_s1(ont: dict) -> dict:
   91|     rows = []
   92|     for section in ITERATED_SECTIONS:
   93|         for name, spec in (ont.get(section) or {}).items():
   94|             lin = spec.get("lineage") or {}
   95|             states = spec.get("states") or []
   96|             formula = spec.get("formula")
   97|             num_den = spec.get("numerator") and spec.get("denominator")
   98|             impl = spec.get("impl")
   99|             source = formula or impl or (
  100|                 f"{spec.get('numerator')}/{spec.get('denominator')}" if num_den else None
  101|             ) or ""
  102|             rows.append({
  103|                 "name": name,
  104|                 "fm_id": spec.get("id"),
  105|                 "section": section,
  106|                 "lifecycle": spec.get("lifecycle"),
  107|                 "formula_or_source": source,
  108|                 "activation_condition": spec.get("bounds") or "",
  109|                 "n_states": len(states) if isinstance(states, list) else 0,
  110|                 "vector_key": lin.get("vector_key"),
  111|                 "vector_index": lin.get("vector_index"),
  112|                 "source_file": _rel(ONTOLOGY),
  113|             })
  114|     # Derive the canonical vector order from the ontology (v6.0 authoritative source for
  115|     # the generated CANONICAL_FEATURES) and mirror the feature_schema hash functions.
  116|     slots = {}
  117|     for row in rows:
  118|         vi = row["vector_index"]
  119|         if isinstance(vi, int) and row["vector_key"]:
  120|             slots.setdefault(vi, row["vector_key"])
  121|     vector = [slots[i] for i in sorted(slots)]
  122|     schema_hash = hashlib.md5("".join(vector).encode()).hexdigest()
  123|     order_hash = hashlib.sha256(json.dumps(list(vector), sort_keys=False).encode()).hexdigest()[:16]
  124|     return {
  125|         "header": {
  126|             "schema_vector_derived_from": _rel(ONTOLOGY),
  127|             "schema_hash_md5": schema_hash,
  128|             "feature_order_hash_sha256_16": order_hash,
  129|             "dim": len(vector),
  130|             "schema_hash_formula": "md5(concat(names)) + sha256(json).hex[:16] mirror of "
  131|                                    "src/features/feature_schema.py:237/243-248 (v6.0 generated vector)",
  132|         },
  133|         "rows": rows,
  134|         "_n": len(rows),
  135|     }

### scripts.analysis.market_language_census:census_s2  (scripts/analysis/market_language_census.py:157-212)
  157| def census_s2(ont: dict, crt_states: dict, crt_id: dict) -> dict:
  158|     # (a) CRT machine states — semantic identity core + predicate activation.
  159|     crt_pred = {}
  160|     for st in (crt_states.get("states") or []):
  161|         if isinstance(st, dict) and st.get("name"):
  162|             crt_pred[st["name"]] = st.get("when") or {}
  163|     crt_rows = []
  164|     identity = crt_id.get("identity") or {}
  165|     for name, stdef in (identity.get("states") or {}).items():
  166|         crt_rows.append({
  167|             "state_name": name,
  168|             "parent": None,
  169|             "defined": stdef.get("defined"),
  170|             "sticky": stdef.get("sticky"),
  171|             "reachable": stdef.get("reachable"),
  172|             "activation_condition": crt_pred.get(name) or None,
  173|             "predicate_source": stdef.get("predicate_source"),
  174|             "source_file": _rel(CRT_IDENTITY),
  175|         })
  176|     # (b) feature-enum states.
  177|     enum_rows = _feature_enum_states(ont)
  178|     # (c) SMC / CHoCH structural — the pure signed combination in smc/choch.py + the
  179|     #     ontology structural identities it composes. No invented state-machine states.
  180|     smc_rows = [{
  181|         "state_name": "change_of_character",
  182|         "parent": None,
  183|         "domain": "{-1, 0, +1}",
  184|         "activation_condition": "break_of_structure != 0 and trend_bias != 0 and "
  185|                                 "sign(break_of_structure) != sign(trend_bias)",
  186|         "source_file": _rel(CHOCH_PY),
  187|         "note": "Pure signed operation over registered features (BOS x trend_bias); the ontology "
  188|                 "explicitly excludes BOS/CHOCH detection state-machines (market_ontology.yaml:32).",
  189|     }]
  190|     # (d) trade / execution vocabulary — from journal schema + planner + crt Trade geometry.
  191|     trade_rows = census_s4()
  192|     return {
  193|         "vocabularies": {
  194|             "crt_machine": {
  195|                 "note": "CRT engine/resolver lifecycle states (constructor-neutral identity).",
  196|                 "rows": crt_rows, "_n": len(crt_rows),
  197|             },
  198|             "feature_enum": {
  199|                 "note": "Feature-value -> meaning map declared in ontology states blocks "
  200|                         "(name/value/condition/description shape).",
  201|                 "rows": enum_rows, "_n": len(enum_rows),
  202|             },
  203|             "smc_choch": {
  204|                 "note": "SMC structural signal (CHoCH) — a signed combination, NOT a state machine.",
  205|                 "rows": smc_rows, "_n": len(smc_rows),
  206|             },
  207|             "trade_execution": {
  208|                 "note": "Trade/execution record + intent + geometry vocabulary.",
  209|                 "rows": trade_rows, "_n": len(trade_rows),
  210|             },
  211|         }
  212|     }

### scripts.analysis.market_language_census:_feature_enum_states  (scripts/analysis/market_language_census.py:139-154)
  139| def _feature_enum_states(ont: dict) -> list:
  140|     rows = []
  141|     for section in ("structural_states", "htf_states"):
  142|         for fname, spec in (ont.get(section) or {}).items():
  143|             for st in (spec.get("states") or []):
  144|                 if not isinstance(st, dict):
  145|                     continue
  146|                 rows.append({
  147|                     "state_name": st.get("name"),
  148|                     "parent": fname,
  149|                     "fm_id": spec.get("id"),
  150|                     "value": st.get("value"),
  151|                     "activation_condition": st.get("condition"),
  152|                     "source_file": _rel(ONTOLOGY),
  153|                 })
  154|         return rows

### scripts.analysis.market_language_census:census_s4  (scripts/analysis/market_language_census.py:235-285)
  235| def census_s4() -> list:
  236|     rows = []
  237| 
  238|     def add(name, definition, source, parent=None, vocabulary="record_field"):
  239|         rows.append({
  240|             "name": name, "definition": definition, "source_file": _rel(source),
  241|             "parent": parent, "vocabulary": vocabulary,
  242|         })
  243| 
  244|     # TradeRecord (src/journal/schema.py).
  245|     fields = {
  246|         "trade_id": "opaque execution-intent id (authoritative identity)",
  247|         "timestamp": "entry timestamp",
  248|         "symbol": "instrument symbol",
  249|         "regime": "market regime classification",
  250|         "config_profile": "config profile reference",
  251|         "confidence": "decision confidence",
  252|         "rr": "reward-to-risk ratio",
  253|         "zone": "zone-gate value",
  254|         "allocated_risk": "allocated risk capital",
  255|         "portfolio_exposure_before": "portfolio exposure before entry",
  256|         "engine_action": "engine decision action",
  257|         "override_action": "override action",
  258|         "result": "WIN | LOSS | BREAKEVEN (outcome after close)",
  259|         "pnl": "realised pnl",
  260|         "duration_candles": "trade duration in candles",
  261|         "drawdown_at_entry": "drawdown at entry",
  262|     }
  263|     for fn, doc in fields.items():
  264|         add(fn, doc, TRADE_SCHEMA_PY)
  265|     # Geometry (src/config_layer/crt_engine_v2.py Trade + backtest position record).
  266|     add("Trade", "CRT trade geometry: id, direction, entry_price, sl_price, tp1_price",
  267| CRT_ENGINE_PY, vocabulary="geometry")
  268|     for f in ("entry_price", "sl_price", "tp1_price"):
  269|         add(f, "trade price level (crt_engine_v2.py Trade)", CRT_ENGINE_PY,
  270|             parent="Trade", vocabulary="geometry")
  271|     add("entry_price_fill", "filled entry price (backtest position record)", BACKTEST_PY,
  272|         parent="Trade", vocabulary="geometry")
  273|     add("tp2_price", "second take-profit level (backtest position record)", BACKTEST_PY,
  274|         parent="Trade", vocabulary="geometry")
  275|     add("risk_pct", "gate-adjusted risk percentage", BACKTEST_PY, parent="Trade",
  276|         vocabulary="geometry")
  277|     add("rr_ratio", "reward/risk ratio on the record", BACKTEST_PY, parent="Trade",
  278|         vocabulary="geometry")
  279|     # Planner intents + delegation note (src/config_layer/execution_planner.py).
  280|     for intent in ("BREAKOUT", "PULLBACK", "LIQ_SWEEP", "REVERSAL", "CONTINUATION", "UNKNOWN"):
  281|         add(intent, "ExecutionPlannerV1_2 trade-intent class", PLANNER_PY,
  282|             parent="intent", vocabulary="intent")
  283|     add("entry_price_plan", "entry price derived by planner; SL/TP delegated to compute_crt_levels",
  284|         PLANNER_PY, parent="intent", vocabulary="intent")
  285|     return rows
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.analysis.market_language_census:_render_md  scripts/analysis/market_language_census.py:471  `def _render_md(res: dict) -> str:`
- scripts.analysis.market_language_census:_summary  scripts/analysis/market_language_census.py:458  `def _summary(res: dict) -> str:`
- scripts.analysis.market_language_census:census_s3  scripts/analysis/market_language_census.py:216  `def census_s3(crt_id: dict, enum_rows: list) -> dict:`
- scripts.analysis.market_language_census:census_s5  scripts/analysis/market_language_census.py:287  `def census_s5(ont: dict, crt_states: dict, shapes: dict, s1: dict) -> dict:`
- scripts.analysis.market_language_census:census_s6  scripts/analysis/market_language_census.py:339  `def census_s6(sections: dict, shape_list: list) -> dict:`
- scripts.analysis.market_language_census:census_s7  scripts/analysis/market_language_census.py:382  `def census_s7(ont: dict, enum_rows: list, shapes: dict, s1: dict) -> dict:`
- scripts.analysis.market_language_census:census_s8  scripts/analysis/market_language_census.py:551  `def census_s8(sections: dict, shape_list: list) -> list:`  - S8 — single canonical vocabulary table: word | type | parent | vocabulary | source_file.
TRIVIAL (omitted, <= 4 lines): _load_yaml, _rel

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.sha256[2], add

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


============================== PACKET D-0130 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0130 (tier D) - root scripts.analysis.mature_semantic_audit:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _native -> _verify_primitive_geometry
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.mature_semantic_audit:main  (scripts/analysis/mature_semantic_audit.py:114-243)
  114| def main() -> int:
  115|     ap = argparse.ArgumentParser(description=__doc__,
  116|                                  formatter_class=argparse.RawDescriptionHelpFormatter)
  117|     ap.add_argument("--csv", default="data/mt5/XAUUSD_M15.csv")
  118|     ap.add_argument("--start-bar", type=int, default=100,
  119|                     help="1-based RAW CSV data row (bar 1 = first row after header). Default 100")
  120|     ap.add_argument("--end-bar", type=int, default=109, help="inclusive. Default 109")
  121|     ap.add_argument("--output-dir", default="results/feature_trace")
  122|     args = ap.parse_args()
  123| 
  124|     csv_path = Path(args.csv) if Path(args.csv).is_absolute() else ROOT / args.csv
  125|     from data_ingestion.corpus_store import load as _corpus_load  # CH-corpus-ssot: the corpus SSOT
  126|     raw = _corpus_load(csv_path, sequence_check=False).frame()
  127|     csv_sha = _sha256(csv_path)
  128| 
  129|     from config_layer.production_config import get_active_version, get_prod_section
  130|     prod_version = get_active_version()
  131|     fp_cfg = get_prod_section("feature_pipeline")
  132| 
  133|     # ── STANDARD production path: run() INCLUDING finalize(). ──
  134|     pipe = FeaturePipeline(raw.copy(), cfg=fp_cfg)
  135|     df, vectors = pipe.run()
  136|     df = df.copy()
  137|     df["timestamp"] = pd.to_datetime(df["timestamp"])
  138| 
  139|     # Locate the requested RAW rows by timestamp (finalize() dropped rows + reset the index).
  140|     raw_ts = pd.to_datetime(raw["timestamp"])
  141|     want_ts = raw_ts.iloc[args.start_bar - 1: args.end_bar].tolist()
  142|     ts_to_pos = {ts: i for i, ts in enumerate(df["timestamp"])}
  143| 
  144|     missing = [str(t) for t in want_ts if t not in ts_to_pos]
  145|     if missing:
  146|         print(f"ERROR: {len(missing)} requested bar(s) did not survive finalize() (still in "
  147|               f"warmup?): {missing}", file=sys.stderr)
  148|         return 1
  149| 
  150|     # Trailing ATR percentile — explains volatility_regime's relative-rank behaviour.
  151|     w = int(fp_cfg["volatility_percentile_window"])
  152|     roll_pct = df["atr_14"].rolling(w, min_periods=1).rank(pct=True)
  153| 
  154|     bars = []
  155|     for offset, ts in enumerate(want_ts):
  156|         bar_number = args.start_bar + offset
  157|         pos = ts_to_pos[ts]
  158|         row = df.iloc[pos]
  159| 
  160|         def grab(cols):
  161|             return {c: _native(row[c]) for c in cols if c in df.columns}
  162| 
  163|         prev_swing_high = df["last_swing_high_price"].shift(1).iloc[pos]
  164|         prev_swing_low = df["last_swing_low_price"].shift(1).iloc[pos]
  165| 
  166|         bars.append({
  167|             "bar_number_raw_csv_1based": bar_number,
  168|             "timestamp": ts.isoformat(),
  169|             "post_finalize_row_index": int(pos),
  170|             "ohlcv": grab(OHLCV_COLS),
  171|             "primitive_geometry": grab(PRIMITIVE_COLS),
  172|             "primitive_geometry_independent_check": _verify_primitive_geometry(row),
  173|             "derived": grab(DERIVED_COLS),
  174|             "structure": grab(STRUCTURE_COLS),
  175|             "internals": {
  176|                 **grab(INTERNAL_COLS),
  177|                 "prev_last_swing_high_price": _native(prev_swing_high),
  178|                 "prev_last_swing_low_price": _native(prev_swing_low),
  179|                 "atr_14_trailing_percentile": _native(roll_pct.iloc[pos]),
  180|                 "atr_14_percentile_window": w,
  181|                 "rows_preceding_in_finalized_frame": int(pos),
  182|             },
  183|             "canonical_vector": [_native(row[c]) for c in CANONICAL_FEATURES],
  184|         })
  185| 
  186|     # Columns computed by production but absent from the 39-dim vector (missing-semantics basis).
  187|     computed_non_canonical = sorted(
  188|         c for c in df.columns
  189|         if c not in CANONICAL_FEATURES and c != "timestamp"
  190|         and pd.api.types.is_numeric_dtype(df[c])
  191|     )
  192| 
  193|     payload = {
  194|         "generator": "scripts/analysis/mature_semantic_audit.py",
  195|         "generated_at_utc": datetime.now(timezone.utc).isoformat(),
  196|         "source_csv": str(csv_path),
  197|         "source_csv_sha256": csv_sha,
  198|         "prod_config_version": prod_version,
  199|         "production_path": "FeaturePipeline.run() INCLUDING finalize()",
  200|         "raw_rows": int(len(raw)),
  201|         "post_finalize_rows": int(len(df)),
  202|         "warmup_rows_dropped": int(len(raw) - len(df)),
  203|         "bar_numbering": "1-based RAW CSV data rows; located post-finalize by timestamp",
  204|         "window": {"start_bar": args.start_bar, "end_bar": args.end_bar,
  205|                    "first_timestamp": want_ts[0].isoformat(),
  206|                    "last_timestamp": want_ts[-1].isoformat()},
  207|         "canonical_feature_count": len(CANONICAL_FEATURES),
  208|         "computed_but_non_canonical_columns": computed_non_canonical,
  209|         "bars": bars,
  210|     }
  211| 
  212|     out_dir = Path(args.output_dir) if Path(args.output_dir).is_absolute() else ROOT / args.output_dir
  213|     out_dir.mkdir(parents=True, exist_ok=True)
  214|     stem = f"mature_semantic_audit_evidence_bars_{args.start_bar:04d}_{args.end_bar:04d}"
  215|     json_path = out_dir / f"{stem}.json"
  216|     json_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
  217| 
  218|     # Flat CSV companion for eyeballing the window as a table.
  219|     flat = []
  220|     for b in bars:
  221|         rec = {"bar": b["bar_number_raw_csv_1based"], "timestamp": b["timestamp"]}
  222|         rec.update(b["ohlcv"]); rec.update(b["primitive_geometry"])
  223|         rec.update(b["derived"]); rec.update(b["structure"])
  224|         rec["prev_last_swing_high_price"] = b["internals"]["prev_last_swing_high_price"]
  225|         rec["prev_last_swing_low_price"] = b["internals"]["prev_last_swing_low_price"]
  226|         rec["atr_14_trailing_percentile"] = b["internals"]["atr_14_trailing_percentile"]
  227|         flat.append(rec)
  228|     csv_out = out_dir / f"{stem}.csv"
  229|     pd.DataFrame(flat).to_csv(csv_out, index=False)
  230| 
  231|     # Geometry-verification summary (a mismatch is a real bug, surfaced loudly).
  232|     bad = [(b["bar_number_raw_csv_1based"], chk["quantity"])
  233|            for b in bars for chk in b["primitive_geometry_independent_check"]
  234|            if chk["matches"] is False]
  235|     print(f"Wrote {json_path}")
  236|     print(f"Wrote {csv_out}")
  237|     print(f"Window: bars {args.start_bar}-{args.end_bar} "
  238|           f"({want_ts[0]} -> {want_ts[-1]}), {len(bars)} bars, all present post-finalize.")
  239|     print(f"Post-finalize rows: {len(df)}/{len(raw)} (warmup dropped: {len(raw) - len(df)})")
  240|     print(f"Primitive-geometry independent check: "
  241|           f"{'ALL MATCH' if not bad else f'MISMATCHES {bad}'}")
  242|     print(f"Computed-but-non-canonical numeric columns: {len(computed_non_canonical)}")
  243|     return 0

### scripts.analysis.mature_semantic_audit:_native  (scripts/analysis/mature_semantic_audit.py:70-80)
   70| def _native(v):
   71|     if v is None:
   72|         return None
   73|     if isinstance(v, (np.floating, float)):
   74|         v = float(v)
   75|         return None if (v != v or v in (float("inf"), float("-inf"))) else v
   76|     if isinstance(v, (np.integer, int)):
   77|         return int(v)
   78|     if isinstance(v, (np.bool_, bool)):
   79|         return bool(v)
   80|     return str(v)

### scripts.analysis.mature_semantic_audit:_verify_primitive_geometry  (scripts/analysis/mature_semantic_audit.py:83-111)
   83| def _verify_primitive_geometry(row) -> list:
   84|     """Independently recompute geometry from raw OHLCV via the immutable candle_math scalars.
   85| 
   86|     A mismatch here is a REAL bug, not a rounding artifact -- the pipeline's vectorized numpy
   87|     forms are contractually bound to these scalars (candle_math.py module docstring).
   88|     """
   89|     o, h, l, c = float(row["open"]), float(row["high"]), float(row["low"]), float(row["close"])
   90|     checks = [
   91|         ("body_size", candle_math.body_size(o, c), row.get("body_size")),
   92|         ("candle_range", candle_math.candle_range(h, l), row.get("candle_range")),
   93|         ("body_ratio", candle_math.body_ratio(o, h, l, c), row.get("body_ratio")),
   94|         ("upper_wick", candle_math.upper_wick(o, h, c), row.get("upper_wick")),
   95|         ("lower_wick", candle_math.lower_wick(o, l, c), row.get("lower_wick")),
   96|         ("total_wick", candle_math.total_wick(o, h, l, c), None),
   97|     ]
   98|     out = []
   99|     for name, scalar_val, pipeline_val in checks:
  100|         pv = None if pipeline_val is None else float(pipeline_val)
  101|         if pv is None:
  102|             match = None
  103|         else:
  104|             match = abs(float(scalar_val) - pv) <= max(1e-6, 1e-6 * abs(pv))
  105|         out.append({
  106|             "quantity": name,
  107|             "independent_scalar_value": _native(scalar_val),
  108|             "production_column_value": _native(pv),
  109|             "matches": match,
  110|         })
  111|     return out
STUBS (callees outside this flow - signature + first docstring line only)
- data_ingestion.corpus_store:load  src/data_ingestion/corpus_store.py:707  `def load(`  - Return THE authoritative corpus for `path` (see the block comment above).
- research.provenance:sha256_file  src/research/provenance.py:171  `def sha256_file(path: str | PathLike) -> str:`  - Streaming SHA-256 hex digest of a file (1 MiB chunks; corpora are large).
- config_layer.production_config:get_active_version  src/config_layer/production_config.py:61  `def get_active_version() -> str:`  - Read version from ACTIVE_VERSION pointer file. Raises RuntimeError if missing/empty.
- config_layer.production_config:get_prod_section  src/config_layer/production_config.py:490  `def get_prod_section(section: str, version: Optional[str] = None) -> dict:`  - Return a raw dict section from the production config JSON.
- features.feature_pipeline:FeaturePipeline.__init__  src/features/feature_pipeline.py:443  `def __init__(`
- features.candle_math:body_size  src/features/candle_math.py:25  `def body_size(open_: float, close: float) -> float:`  - Absolute candle body: |close - open|.
- features.candle_math:candle_range  src/features/candle_math.py:30  `def candle_range(high: float, low: float) -> float:`  - Full candle range: high - low. (Historically mislabelled `wick_size`.)
- features.candle_math:body_ratio  src/features/candle_math.py:50  `def body_ratio(open_: float, high: float, low: float, close: float) -> float:`  - Canonical body ratio: body_size / candle_range, bounded [0, 1].
- features.candle_math:upper_wick  src/features/candle_math.py:35  `def upper_wick(open_: float, high: float, close: float) -> float:`  - Upper rejection wick: high - max(open, close).
- features.candle_math:lower_wick  src/features/candle_math.py:40  `def lower_wick(open_: float, low: float, close: float) -> float:`  - Lower rejection wick: min(open, close) - low.
- features.candle_math:total_wick  src/features/candle_math.py:45  `def total_wick(open_: float, high: float, low: float, close: float) -> float:`  - Combined wick length: upper_wick + lower_wick == candle_range - body_size.

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.frame[2], ?.rank[2]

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


============================== PACKET D-0133 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0133 (tier D) - root scripts.analysis.mother_range_inside_close:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _native -> build_blocks -> _hours_for -> analyse -> assert_causality -> summarise -> pick_examples
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-120: Every corpus now carries an explicit, configured clock identity (provider / broker / clock_id) and the Corpus SSOT normalizes it to canonica

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.mother_range_inside_close:main  (scripts/analysis/mother_range_inside_close.py:273-365)
  273| def main() -> int:
  274|     ap = argparse.ArgumentParser(description=__doc__,
  275|                                  formatter_class=argparse.RawDescriptionHelpFormatter)
  276|     ap.add_argument("--csv", default="data/mt5/XAUUSD_M15.csv")
  277|     ap.add_argument("--block-bars", type=int, nargs="+", default=[16, 96],
  278|                     help="Configurable block size(s) x in M15 bars. 16=4h, 96=nominal 1d.")
  279|     ap.add_argument("--blocking", choices=["both", "positional", "calendar"], default="both")
  280|     ap.add_argument("--big-rule", choices=["percentile", "atr_mult", "none"], default="percentile")
  281|     ap.add_argument("--big-pct", type=float, default=90.0)
  282|     ap.add_argument("--big-k", type=float, default=1.5)
  283|     ap.add_argument("--lookback", type=int, default=100)
  284|     ap.add_argument("--output-dir", default="results/mother_range")
  285|     args = ap.parse_args()
  286| 
  287|     csv_path = Path(args.csv) if Path(args.csv).is_absolute() else ROOT / args.csv
  288|     if not csv_path.exists():
  289|         print(f"ERROR: csv not found: {csv_path}", file=sys.stderr)
  290|         return 1
  291| 
  292|     from data_ingestion.corpus_store import load as _corpus_load  # CH-corpus-ssot: the corpus SSOT
  293|     raw = _corpus_load(csv_path, sequence_check=False).frame()
  294|     raw["ts"] = pd.to_datetime(raw["timestamp"])
  295|     raw["row"] = np.arange(len(raw))       # 0-based CSV data-row index (the traceability anchor)
  296| 
  297|     out_dir = Path(args.output_dir) if Path(args.output_dir).is_absolute() else ROOT / args.output_dir
  298|     out_dir.mkdir(parents=True, exist_ok=True)
  299| 
  300|     modes = ["positional", "calendar"] if args.blocking == "both" else [args.blocking]
  301| 
  302|     # Dataset-truth facts, measured not assumed.
  303|     per_day = raw.groupby(raw["ts"].dt.date).size()
  304|     payload = {
  305|         "generator": "scripts/analysis/mother_range_inside_close.py",
  306|         "generated_at_utc": datetime.now(timezone.utc).isoformat(),
  307|         "source_csv": str(csv_path), "source_csv_sha256": _sha256(csv_path),
  308|         "total_bars": int(len(raw)),
  309|         "date_range": [_native(raw["ts"].min()), _native(raw["ts"].max())],
  310|         "dataset_truth": {
  311|             "bars_per_trading_day_median": _native(per_day.median()),
  312|             "bars_per_trading_day_max": _native(per_day.max()),
  313|             "trading_days": int(len(per_day)),
  314|             "note": "A full trading day here is 92 bars (01:00-23:45 UTC), NOT 96 -- the "
  315|                     "00:00-00:45 hour is absent. So x=96 is not '1 day' for this dataset; "
  316|                     "positional 96-bar blocks drift 4 bars/day, compounding.",
  317|         },
  318|         "parameters": {"block_bars": args.block_bars, "blocking": args.blocking,
  319|                        "big_rule": args.big_rule, "big_pct": args.big_pct,
  320|                        "big_k": args.big_k, "lookback": args.lookback},
  321|         "results": [], "examples": {},
  322|     }
  323| 
  324|     print(f"Source: {csv_path.name}  bars={len(raw)}  "
  325|           f"trading days={len(per_day)} (median {per_day.median():.0f} bars/day)")
  326|     print()
  327| 
  328|     for x in args.block_bars:
  329|         for mode in modes:
  330|             blocks = build_blocks(raw, x, mode)
  331|             if blocks.empty or len(blocks) < 2:
  332|                 print(f"  x={x:<4} {mode:<11} SKIPPED (fewer than 2 blocks)")
  333|                 continue
  334|             m = analyse(blocks, x, mode, args.big_rule, args.big_pct, args.big_k, args.lookback)
  335|             assert_causality(m, mode, x)
  336|             if mode == "positional":
  337|                 assert (m["m_n_bars"] == x).all(), \
  338|                     f"positional blocks must all hold exactly {x} bars"
  339| 
  340|             s = summarise(m, x, mode)
  341|             payload["results"].append(s)
  342|             payload["examples"][f"x{x}_{mode}"] = pick_examples(m)
  343| 
  344|             csv_out = out_dir / f"mother_range_x{x}_{mode}_blocks.csv"
  345|             m.to_csv(csv_out, index=False)
  346| 
  347|             def _pct(v):
  348|                 return f"{v:5.1f}%" if v is not None else "  N/A "
  349| 
  350|             def _pp(v):
  351|                 return f"{v:+5.1f}pp" if v is not None else "   N/A"
  352| 
  353|             print(f"  x={x:<4} {mode:<11} pairs={s['total_pairs']:<5} "
  354|                   f"bars/block[{s['bars_per_block']['min']}-{s['bars_per_block']['max']}]  "
  355|                   f"inside(all)={_pct(s['inside_close_rate_all_pct'])}  "
  356|                   f"inside(BIG)={_pct(s['inside_close_rate_big_pct'])} "
  357|                   f"(n={s['inside_close_n_big']})  lift={_pp(s['lift_big_over_baseline_pp'])}"
  358|                   + ("  [BIG filter never activated: too few pairs for --lookback]"
  359|                      if s["inside_close_n_big"] == 0 and args.big_rule != "none" else ""))
  360| 
  361|     json_path = out_dir / "mother_range_stats.json"
  362|     json_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
  363|     print(f"\nWrote {json_path}")
  364|     print(f"Wrote {len(payload['results'])} per-block trace CSV(s) to {out_dir}")
  365|     return 0

### scripts.analysis.mother_range_inside_close:_native  (scripts/analysis/mother_range_inside_close.py:75-87)
   75| def _native(v):
   76|     if v is None:
   77|         return None
   78|     if isinstance(v, (np.floating, float)):
   79|         v = float(v)
   80|         return None if (v != v or np.isinf(v)) else v
   81|     if isinstance(v, (np.integer, int)):
   82|         return int(v)
   83|     if isinstance(v, (np.bool_, bool)):
   84|         return bool(v)
   85|     if isinstance(v, pd.Timestamp):
   86|         return v.isoformat()
   87|     return str(v)

### scripts.analysis.mother_range_inside_close:build_blocks  (scripts/analysis/mother_range_inside_close.py:92-135)
   92| def build_blocks(df: pd.DataFrame, x: int, mode: str) -> pd.DataFrame:
   93|     """Return one row per block with H/L/C plus the SOURCE ROW PROVENANCE of every quantity.
   94| 
   95|     `df` must carry a `row` column = the original 0-based CSV data-row index, so every emitted
   96|     block can be traced back to exact source rows.
   97|     """
   98|     if mode == "positional":
   99|         n_full = len(df) // x
  100|         if n_full < 2:
  101|             return pd.DataFrame()
  102|         # Trailing partial block is DROPPED, never truncated into a short block.
  103|         d = df.iloc[:n_full * x].copy()
  104|         d["blk"] = np.arange(n_full * x) // x
  105|     elif mode == "calendar":
  106|         hours = _hours_for(x)
  107|         d = df.copy()
  108|         if hours >= 24:
  109|             # Daily (or coarser) anchoring: floor to the calendar day.
  110|             d["blk"] = d["ts"].dt.floor(f"{int(hours)}h") if hours == 24 else \
  111|                        d["ts"].dt.floor(f"{int(hours)}h")
  112|         else:
  113|             d["blk"] = d["ts"].dt.floor(f"{hours:g}h")
  114|     else:
  115|         raise ValueError(f"unknown blocking mode {mode!r}")
  116| 
  117|     g = d.groupby("blk", sort=True)
  118|     blocks = pd.DataFrame({
  119|         "n_bars": g.size(),
  120|         "row_start": g["row"].min(),
  121|         "row_end": g["row"].max(),
  122|         "ts_start": g["ts"].min(),
  123|         "ts_end": g["ts"].max(),
  124|         "H": g["high"].max(),
  125|         "L": g["low"].min(),
  126|         "C": g["close"].last(),
  127|         # Provenance: WHICH bar set the high / the low.
  128|         "H_row": g.apply(lambda t: t.loc[t["high"].idxmax(), "row"], include_groups=False),
  129|         "L_row": g.apply(lambda t: t.loc[t["low"].idxmin(), "row"], include_groups=False),
  130|         "H_ts": g.apply(lambda t: t.loc[t["high"].idxmax(), "ts"], include_groups=False),
  131|         "L_ts": g.apply(lambda t: t.loc[t["low"].idxmin(), "ts"], include_groups=False),
  132|         "C_row": g["row"].max(),
  133|         "C_ts": g["ts"].max(),
  134|     }).reset_index(drop=True)
  135|     return blocks

### scripts.analysis.mother_range_inside_close:analyse  (scripts/analysis/mother_range_inside_close.py:140-189)
  140| def analyse(blocks: pd.DataFrame, x: int, mode: str, big_rule: str,
  141|             big_pct: float, big_k: float, lookback: int) -> pd.DataFrame:
  142|     """Pair each block with its successor and evaluate the inside-close condition."""
  143|     if len(blocks) < 2:
  144|         return pd.DataFrame()
  145| 
  146|     b = blocks
  147|     # Block 1 = the mother (row i), block 2 = its successor (row i+1).
  148|     m = pd.DataFrame({
  149|         "pair_id": np.arange(len(b) - 1),
  150|         "x": x,
  151|         "blocking_mode": mode,
  152|         # --- mother block (block 1) ---
  153|         "m_row_start": b["row_start"].values[:-1], "m_row_end": b["row_end"].values[:-1],
  154|         "m_ts_start": b["ts_start"].values[:-1],   "m_ts_end": b["ts_end"].values[:-1],
  155|         "m_n_bars": b["n_bars"].values[:-1],
  156|         "H1": b["H"].values[:-1], "H1_row": b["H_row"].values[:-1], "H1_ts": b["H_ts"].values[:-1],
  157|         "L1": b["L"].values[:-1], "L1_row": b["L_row"].values[:-1], "L1_ts": b["L_ts"].values[:-1],
  158|         # --- test block (block 2) ---
  159|         "t_row_start": b["row_start"].values[1:], "t_row_end": b["row_end"].values[1:],
  160|         "t_ts_start": b["ts_start"].values[1:],   "t_ts_end": b["ts_end"].values[1:],
  161|         "t_n_bars": b["n_bars"].values[1:],
  162|         "C2": b["C"].values[1:], "C2_row": b["C_row"].values[1:], "C2_ts": b["C_ts"].values[1:],
  163|     })
  164|     m["R1"] = m["H1"] - m["L1"]
  165| 
  166|     # --- the condition + the score ---
  167|     m["inside"] = (m["C2"] >= m["L1"]) & (m["C2"] <= m["H1"])
  168|     m["InsideScore"] = np.where(m["R1"] > 0, (m["C2"] - m["L1"]) / m["R1"].replace(0, np.nan), np.nan)
  169| 
  170|     # --- BIG-MOTHER filter, built from PRIOR blocks only (shift(1) => never self-referential) ---
  171|     r1 = m["R1"]
  172|     if big_rule == "percentile":
  173|         thr = r1.rolling(lookback, min_periods=max(10, lookback // 4)).quantile(big_pct / 100.0).shift(1)
  174|         rule_desc = f"R1 > P{big_pct:g} of trailing {lookback} PRIOR block ranges"
  175|     elif big_rule == "atr_mult":
  176|         thr = (r1.rolling(lookback, min_periods=max(10, lookback // 4)).mean() * big_k).shift(1)
  177|         rule_desc = f"R1 > {big_k:g} x ATR({lookback}) of PRIOR block ranges"
  178|     elif big_rule == "none":
  179|         thr = pd.Series(np.nan, index=m.index)
  180|         rule_desc = "no filter (every mother block qualifies)"
  181|     else:
  182|         raise ValueError(f"unknown big_rule {big_rule!r}")
  183|     m["big_threshold"] = thr
  184|     m["big_rule"] = rule_desc
  185|     m["big_pass"] = (r1 > thr) if big_rule != "none" else True
  186| 
  187|     # --- CAUSALITY PROOF (asserted below): highest source row touched vs C2's own row ---
  188|     m["max_source_row"] = m[["m_row_end", "t_row_end"]].max(axis=1)
  189|     return m

### scripts.analysis.mother_range_inside_close:assert_causality  (scripts/analysis/mother_range_inside_close.py:192-203)
  192| def assert_causality(m: pd.DataFrame, mode: str, x: int) -> None:
  193|     bad = m[m["max_source_row"] > m["C2_row"]]
  194|     if len(bad):
  195|         raise AssertionError(
  196|             f"CAUSALITY VIOLATION ({mode}, x={x}): {len(bad)} pair(s) reference a source row "
  197|             f"after C2's own bar. First: pair_id={bad.iloc[0]['pair_id']}")
  198|     # mother block must strictly precede the test block
  199|     bad2 = m[m["m_row_end"] >= m["t_row_start"]]
  200|     if len(bad2):
  201|         raise AssertionError(
  202|             f"ORDERING VIOLATION ({mode}, x={x}): {len(bad2)} pair(s) have a mother block that "
  203|             f"does not strictly precede its test block.")

### scripts.analysis.mother_range_inside_close:summarise  (scripts/analysis/mother_range_inside_close.py:206-237)
  206| def summarise(m: pd.DataFrame, x: int, mode: str) -> dict:
  207|     valid = m["R1"].notna() & (m["R1"] > 0)
  208|     big = valid & m["big_pass"].fillna(False)
  209|     ins_all = m.loc[valid, "inside"]
  210|     ins_big = m.loc[big, "inside"]
  211|     score_inside = m.loc[valid & m["inside"], "InsideScore"].dropna()
  212| 
  213|     def dist(s):
  214|         if s.empty:
  215|             return {"n": 0}
  216|         return {"n": int(len(s)), "min": _native(s.min()), "max": _native(s.max()),
  217|                 "mean": _native(s.mean()), "median": _native(s.median()),
  218|                 "std": _native(s.std(ddof=1)),
  219|                 "p25": _native(s.quantile(0.25)), "p75": _native(s.quantile(0.75))}
  220| 
  221|     base = float(ins_all.mean()) * 100 if len(ins_all) else float("nan")
  222|     bigr = float(ins_big.mean()) * 100 if len(ins_big) else float("nan")
  223|     return {
  224|         "x": x, "blocking_mode": mode,
  225|         "total_blocks": int(len(m) + 1), "total_pairs": int(len(m)),
  226|         "bars_per_block": {"min": _native(m["m_n_bars"].min()),
  227|                            "median": _native(m["m_n_bars"].median()),
  228|                            "max": _native(m["m_n_bars"].max())},
  229|         "inside_close_rate_all_pct": _native(base),
  230|         "inside_close_n_all": int(valid.sum()),
  231|         "inside_close_rate_big_pct": _native(bigr),
  232|         "inside_close_n_big": int(big.sum()),
  233|         "lift_big_over_baseline_pp": _native(bigr - base),
  234|         "R1_distribution": dist(m.loc[valid, "R1"]),
  235|         "InsideScore_when_inside": dist(score_inside),
  236|         "InsideScore_all_pairs": dist(m.loc[valid, "InsideScore"].dropna()),
  237|     }

### scripts.analysis.mother_range_inside_close:pick_examples  (scripts/analysis/mother_range_inside_close.py:240-270)
  240| def pick_examples(m: pd.DataFrame) -> dict:
  241|     """Rule-selected, hand-verifiable examples -- never cherry-picked."""
  242|     valid = m["R1"].notna() & (m["R1"] > 0)
  243|     v = m[valid]
  244|     if v.empty:
  245|         return {}
  246| 
  247|     def rec(row, rule):
  248|         return {"selection_rule": rule, **{k: _native(row[k]) for k in (
  249|             "pair_id", "x", "blocking_mode", "m_row_start", "m_row_end", "m_ts_start", "m_ts_end",
  250|             "m_n_bars", "H1", "H1_row", "H1_ts", "L1", "L1_row", "L1_ts", "R1",
  251|             "t_row_start", "t_row_end", "C2", "C2_row", "C2_ts",
  252|             "inside", "InsideScore", "big_threshold", "big_pass")}}
  253| 
  254|     out = {"largest_mother_range": rec(v.loc[v["R1"].idxmax()], "argmax of R1")}
  255|     ins = v[v["inside"]]
  256|     if not ins.empty:
  257|         mid = (ins["InsideScore"] - 0.5).abs()
  258|         out["deepest_mid_range_close"] = rec(ins.loc[mid.idxmin()],
  259|                                              "inside pair whose InsideScore is nearest 0.50")
  260|         big_ins = ins[ins["big_pass"].fillna(False)]
  261|         if not big_ins.empty:
  262|             out["largest_big_mother_that_closed_inside"] = rec(
  263|                 big_ins.loc[big_ins["R1"].idxmax()],
  264|                 "argmax of R1 among big-filtered pairs that closed INSIDE")
  265|     outside = v[~v["inside"]]
  266|     if not outside.empty:
  267|         out["clean_outside_close"] = rec(
  268|             outside.loc[(outside["C2"] - outside["H1"]).abs().idxmax()],
  269|             "argmax |C2 - H1| among pairs that closed OUTSIDE (most decisive rejection)")
  270|     return out
STUBS (callees outside this flow - signature + first docstring line only)
- data_ingestion.corpus_store:load  src/data_ingestion/corpus_store.py:707  `def load(`  - Return THE authoritative corpus for `path` (see the block comment above).
- research.provenance:sha256_file  src/research/provenance.py:171  `def sha256_file(path: str | PathLike) -> str:`  - Streaming SHA-256 hex digest of a file (1 MiB chunks; corpora are large).
- config_layer.m15_structural_range:M15StructuralLiquidityRange.size  src/config_layer/m15_structural_range.py:58  `def size(self) -> float:`
TRIVIAL (omitted, <= 4 lines): _hours_for

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.frame[2], _pct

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


============================== PACKET D-0135 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0135 (tier D) - root scripts.analysis.ohlcv_census:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> build_records -> _rel -> _scan_csv -> _resolve_headers -> _parse_ts -> _fast_ts -> _classify
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.ohlcv_census:main  (scripts/analysis/ohlcv_census.py:578-620)
  578| def main() -> int:
  579|     ap = argparse.ArgumentParser(description=__doc__)
  580|     ap.add_argument("--timestamp", default=DEFAULT_TIMESTAMP,
  581|                     help="pinned generated_at_utc (determinism: no wall-clock)")
  582|     ap.add_argument("--check", action="store_true",
  583|                     help="compare against existing outputs; exit 1 on diff; write nothing")
  584|     args = ap.parse_args()
  585| 
  586|     records = build_records()
  587|     rollup = logical_rollup(records)
  588|     meta = {
  589|         "_doc": (
  590|             "PHASE 1 (OHLCV Truth Closure) PASS-A corpus fingerprint manifest. "
  591|             "GENERATED deterministically by scripts/analysis/ohlcv_census.py — "
  592|             "regenerate, never hand-edit. Physical-artifact identity + integrity "
  593|             "statistics + declared authority rules. Census is evidence, not a "
  594|             "closure verdict."
  595|         ),
  596|         "schema_version": "1.0.0",
  597|         "generator": f"scripts/analysis/ohlcv_census.py v{SCRIPT_VERSION}",
  598|         "generated_at_utc": args.timestamp,
  599|         "repository_commit": _git("rev-parse", "HEAD"),
  600|         "branch": _git("rev-parse", "--abbrev-ref", "HEAD"),
  601|         "authority_rules": AUTHORITY_RULES,
  602|     }
  603|     manifest = {**meta,
  604|                 "n_physical_artifacts": len(records),
  605|                 "n_logical_corpora": len(rollup),
  606|                 "logical_rollup": rollup,
  607|                 "artifacts": records}
  608|     js = json.dumps(manifest, indent=2) + "\n"
  609|     md = render_md(records, rollup, meta)
  610| 
  611|     if args.check:
  612|         ok = (OUT_JSON.read_text(encoding="utf-8") == js
  613|               and OUT_MD.read_text(encoding="utf-8") == md)
  614|         print("DETERMINISM_CHECK =", "PASS" if ok else "FAIL")
  615|         return 0 if ok else 1
  616|     OUT_JSON.write_text(js, encoding="utf-8")
  617|     OUT_MD.write_text(md, encoding="utf-8")
  618|     print(f"wrote {OUT_JSON.name}: {len(records)} artifacts, {len(rollup)} logical corpora")
  619|     print(f"wrote {OUT_MD.name}")
  620|     return 0

### scripts.analysis.ohlcv_census:build_records  (scripts/analysis/ohlcv_census.py:343-412)
  343| def build_records() -> list[dict]:
  344|     files = sorted(_ROOT.glob("data/**/*.csv")) + sorted(_ROOT.glob("data/**/*.parquet"))
  345|     extra = _ROOT / "btc_daily.csv"
  346|     if extra.is_file():
  347|         files.append(extra)
  348|     files = sorted(set(files), key=lambda p: _rel(p))
  349| 
  350|     records = []
  351|     for p in files:
  352|         rel = _rel(p)
  353|         stem = p.stem
  354|         if p.suffix == ".parquet":
  355|             scan = {"schema_class": "PARQUET_UNREAD", "rows": None,
  356|                     "note": "stdlib census cannot read parquet; stats UNKNOWN"}
  357|         else:
  358|             try:
  359|                 scan = _scan_csv(p)
  360|             except Exception as exc:  # recon never crashes on one bad file
  361|                 scan = {"schema_class": "SCAN_ERROR", "rows": None,
  362|                         "scan_error": f"{type(exc).__name__}: {exc}"}
  363|         auth, rule, conf, excl = _classify(rel, stem, scan["schema_class"])
  364|         sym, tf, marker = _split_stem(stem)
  365|         family = rel.split("/")[1] if rel.startswith("data/") and rel.count("/") >= 2 \
  366|             else ("data_root" if rel.startswith("data/") else "repo_root")
  367|         logical = f"{sym}_{tf}" if sym and tf and not marker else stem.upper()
  368|         parents: list[str] = []
  369|         if rule == "RULE-RESAMPLED" and sym:
  370|             parents = [f"data/{sym}_M15.csv"]
  371|         elif rule == "RULE-DERIVED-SUFFIX" and sym and tf:
  372|             cand = p.parent / f"{sym}_{tf}.csv"
  373|             if cand.is_file():
  374|                 parents = [_rel(cand)]
  375|         rec = {
  376|             "physical_artifact_id": "PA-" + hashlib.sha256(rel.lower().encode()).hexdigest()[:12],
  377|             "physical_path": rel,
  378|             "size_bytes": p.stat().st_size,
  379|             "sha256": _sha256(p),
  380|             "corpus_family_id": family,
  381|             "logical_corpus_id": logical,
  382|             "instrument": sym or "UNKNOWN",
  383|             "timeframe": tf or "UNKNOWN",
  384|             "authority_class": auth,
  385|             "authority_rule": rule,
  386|             "authority_evidence": AUTHORITY_RULES[rule],
  387|             "authority_confidence": conf,
  388|             "excluded_reason": excl,
  389|             "derivation_parent_ids": parents,
  390|             "source_provenance": (
  391|                 "mt5_broker_ipc" if rule == "RULE-PROVIDER-MT5" else
  392|                 "binance_rest" if rule == "RULE-PROVIDER-BINANCE" else
  393|                 "resample_of_root_m15" if rule == "RULE-RESAMPLED" else
  394|                 "UNKNOWN"),
  395|         }
  396|         rec.update(scan)
  397|         records.append(rec)
  398| 
  399|     # duplicate content groups
  400|     by_hash: dict[str, list[dict]] = {}
  401|     for r in records:
  402|         by_hash.setdefault(r["sha256"], []).append(r)
  403|     gid = 0
  404|     for h in sorted(by_hash):
  405|         group = by_hash[h]
  406|         if len(group) > 1:
  407|             gid += 1
  408|             for r in group:
  409|                 r["duplicate_content_group"] = f"DUP-{gid:03d}"
  410|         else:
  411|             group[0]["duplicate_content_group"] = None
  412|     return records

### scripts.analysis.ohlcv_census:_scan_csv  (scripts/analysis/ohlcv_census.py:196-301)
  196| def _scan_csv(p: Path) -> dict:
  197|     rec: dict = {"schema_class": None, "header": None}
  198|     with open(p, newline="", encoding="utf-8-sig") as f:
  199|         reader = csv.reader(f)
  200|         try:
  201|             headers = [h.strip() for h in next(reader)]
  202|         except StopIteration:
  203|             rec["schema_class"] = "EMPTY_FILE"
  204|             rec["rows"] = 0
  205|             return rec
  206|         rec["header"] = headers
  207|         res = _resolve_headers(headers)
  208|         required = {"timestamp", "open", "high", "low", "close", "volume"}
  209|         if not required.issubset(res.keys()):
  210|             rec["schema_class"] = "NON_OHLCV"
  211|             rec["rows"] = sum(1 for _ in reader)
  212|             rec["missing_columns"] = sorted(required - set(res.keys()))
  213|             return rec
  214|         rec["schema_class"] = ("OHLCV_PLUS_EXTRA" if len(headers) > 6 else "OHLCV")
  215| 
  216|         ts_i = res["timestamp"]
  217|         split = ts_i == -1
  218|         o_i, h_i, l_i, c_i, v_i = (res["open"], res["high"], res["low"],
  219|                                    res["close"], res["volume"])
  220|         n = dup = ooo = 0
  221|         zero_vol = neg_vol = nonfinite = ohlc_viol = unparse_num = unparse_ts = 0
  222|         first_ts = last_ts = prev = None
  223|         fmts: Counter = Counter()
  224|         deltas: Counter = Counter()
  225|         max_gap_s = 0
  226|         gaps = 0
  227|         seen: set = set()
  228|         for row in reader:
  229|             if not row or all(not cell.strip() for cell in row):
  230|                 continue
  231|             n += 1
  232|             raw_ts = (row[res["_date_col"]].strip() + " " + row[res["_time_col"]].strip()
  233|                       if split else row[ts_i].strip())
  234|             ts, fmt = _parse_ts(raw_ts)
  235|             fmts[fmt] += 1
  236|             if ts is None:
  237|                 unparse_ts += 1
  238|                 prev = None
  239|                 continue
  240|             if first_ts is None:
  241|                 first_ts = ts
  242|             last_ts = ts
  243|             if ts in seen:
  244|                 dup += 1
  245|             seen.add(ts)
  246|             if prev is not None:
  247|                 if ts < prev:
  248|                     ooo += 1
  249|                 else:
  250|                     d = int((ts - prev).total_seconds())
  251|                     if d > 0:
  252|                         deltas[d] += 1
  253|             prev = ts
  254|             try:
  255|                 o, hi, lo, cl, v = (float(row[o_i]), float(row[h_i]),
  256|                                     float(row[l_i]), float(row[c_i]),
  257|                                     float(row[v_i]))
  258|             except (ValueError, IndexError):
  259|                 unparse_num += 1
  260|                 continue
  261|             for val in (o, hi, lo, cl, v):
  262|                 if math.isnan(val) or math.isinf(val):
  263|                     nonfinite += 1
  264|                     break
  265|             if v == 0:
  266|                 zero_vol += 1
  267|             elif v < 0:
  268|                 neg_vol += 1
  269|             if hi < lo or hi < o or hi < cl or lo > o or lo > cl:
  270|                 ohlc_viol += 1
  271|         modal = None
  272|         if deltas:
  273|             modal = deltas.most_common(1)[0][0]
  274|             # ties: pick smallest for determinism
  275|             top = deltas.most_common(1)[0][1]
  276|             modal = min(d for d, c in deltas.items() if c == top)
  277|             for d, c in sorted(deltas.items()):
  278|                 if d > modal:
  279|                     gaps += c
  280|                     max_gap_s = max(max_gap_s, d)
  281|         rec.update({
  282|             "rows": n,
  283|             "first_timestamp": first_ts.isoformat(sep=" ") if first_ts else None,
  284|             "last_timestamp": last_ts.isoformat(sep=" ") if last_ts else None,
  285|             "timestamp_formats": dict(sorted(fmts.items())),
  286|             "timezone": "NAIVE (no offset in data; UTC is an ASSUMPTION — see temporal report)",
  287|             "duplicate_timestamps": dup,
  288|             "out_of_order_timestamps": ooo,
  289|             "unparseable_timestamps": unparse_ts,
  290|             "unparseable_numeric_rows": unparse_num,
  291|             "modal_delta_seconds": modal,
  292|             "gap_events_gt_modal": gaps,
  293|             "largest_gap_seconds": max_gap_s,
  294|             "zero_volume_rows": zero_vol,
  295|             "zero_volume_rate": round(zero_vol / n, 6) if n else None,
  296|             "volume_all_zero": bool(n and zero_vol == n),
  297|             "negative_volume_rows": neg_vol,
  298|             "nonfinite_rows": nonfinite,
  299|             "ohlc_violations": ohlc_viol,
  300|         })
  301|         return rec

### scripts.analysis.ohlcv_census:_resolve_headers  (scripts/analysis/ohlcv_census.py:179-192)
  179| def _resolve_headers(headers: list[str]) -> dict:
  180|     lower = {h.strip().lower(): i for i, h in enumerate(headers)}
  181|     resolved: dict = {}
  182|     for canonical, aliases in OHLCV_HEADER_ALIASES.items():
  183|         for alias in aliases:
  184|             if alias in lower:
  185|                 resolved[canonical] = lower[alias]
  186|                 break
  187|     # split date+time satisfies "timestamp" (CandleLoader convention)
  188|     if "timestamp" not in resolved and "date" in lower and "time" in lower:
  189|         resolved["timestamp"] = -1  # sentinel: split columns
  190|         resolved["_date_col"] = lower["date"]
  191|         resolved["_time_col"] = lower["time"]
  192|     return resolved

### scripts.analysis.ohlcv_census:_parse_ts  (scripts/analysis/ohlcv_census.py:147-158)
  147| def _parse_ts(raw: str):
  148|     """Return (datetime|None, format_label). Mirrors ohlcv_schema formats."""
  149|     raw = raw.strip()
  150|     dt = _fast_ts(raw)
  151|     if dt is not None:
  152|         return dt, "canonical"
  153|     for fmt in OHLCV_DATE_FORMATS:
  154|         try:
  155|             return datetime.strptime(raw, fmt), fmt
  156|         except ValueError:
  157|             continue
  158|     return None, "UNPARSEABLE"

### scripts.analysis.ohlcv_census:_fast_ts  (scripts/analysis/ohlcv_census.py:131-144)
  131| def _fast_ts(raw: str):
  132|     """Parse 'YYYY-MM-DD HH:MM:SS' / 'YYYY-MM-DD HH:MM' without strptime."""
  133|     try:
  134|         if len(raw) == 19:
  135|             return datetime(int(raw[0:4]), int(raw[5:7]), int(raw[8:10]),
  136|                             int(raw[11:13]), int(raw[14:16]), int(raw[17:19]))
  137|         if len(raw) == 16:
  138|             return datetime(int(raw[0:4]), int(raw[5:7]), int(raw[8:10]),
  139|                             int(raw[11:13]), int(raw[14:16]))
  140|         if len(raw) == 10:
  141|             return datetime(int(raw[0:4]), int(raw[5:7]), int(raw[8:10]))
  142|     except ValueError:
  143|         return None
  144|     return None

### scripts.analysis.ohlcv_census:_classify  (scripts/analysis/ohlcv_census.py:316-340)
  316| def _classify(rel: str, stem: str, schema_class: str) -> tuple[str, str, str, str]:
  317|     """Return (authority_class, rule_id, confidence, excluded_reason)."""
  318|     low = rel.lower()
  319|     if "_rejected" in low:
  320|         return "QUARANTINED", "RULE-QUARANTINE", "HIGH", ""
  321|     if "_archive" in low:
  322|         return "ARCHIVED", "RULE-ARCHIVE", "HIGH", ""
  323|     if schema_class in ("NON_OHLCV", "EMPTY_FILE", "PARQUET_UNREAD"):
  324|         return "EXCLUDED", "RULE-NON-OHLCV", "HIGH", schema_class
  325|     sym, tf, marker = _split_stem(stem)
  326|     if marker:
  327|         return "DERIVED", "RULE-DERIVED-SUFFIX", "MEDIUM", ""
  328|     if low.startswith("data/resampled/"):
  329|         return "DERIVED", "RULE-RESAMPLED", "MEDIUM", ""
  330|     canonical_pattern = sym is not None and tf is not None
  331|     if low.startswith("data/mt5/") and canonical_pattern:
  332|         return "AUTHORITATIVE_RAW", "RULE-PROVIDER-MT5", "MEDIUM", ""
  333|     if low.startswith("data/binance/") and canonical_pattern:
  334|         return "AUTHORITATIVE_RAW", "RULE-PROVIDER-BINANCE", "MEDIUM", ""
  335|     if low.startswith("data/yfinance/"):
  336|         return ("AUTHORITATIVE_RAW", "RULE-PROVIDER-YFINANCE", "LOW", "") \
  337|             if canonical_pattern else ("UNKNOWN", "RULE-UNMATCHED", "UNKNOWN", "")
  338|     if canonical_pattern and low.count("/") == 1 and low.startswith("data/"):
  339|         return "AUTHORITATIVE_CANONICAL", "RULE-ROOT-CANONICAL", "LOW", ""
  340|     return "UNKNOWN", "RULE-UNMATCHED", "UNKNOWN", ""
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.analysis.ohlcv_census:logical_rollup  scripts/analysis/ohlcv_census.py:415  `def logical_rollup(records: list[dict]) -> list[dict]:`  - One row per logical corpus id over ACTIVE claimants (non-quarantined,
- scripts.analysis.ohlcv_census:_git  scripts/analysis/ohlcv_census.py:169  `def _git(*args: str) -> str:`
- scripts.analysis.ohlcv_census:render_md  scripts/analysis/ohlcv_census.py:441  `def render_md(records, rollup, meta) -> str:`
- scripts.analysis.ohlcv_census:_split_stem  scripts/analysis/ohlcv_census.py:305  `def _split_stem(stem: str):`  - Return (symbol, tf, derived_marker) from a filename stem.
- scripts.analysis.ohlcv_census:_sha256  scripts/analysis/ohlcv_census.py:161  `def _sha256(p: Path) -> str:`
TRIVIAL (omitted, <= 4 lines): _rel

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


============================== PACKET D-0141 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0141 (tier D) - root scripts.analysis.p3b_session_relax_diag:_resolve_data_file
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _resolve_data_file -> _run_one [i] -> _trans_counts [i] -> _tc [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.p3b_session_relax_diag:_resolve_data_file  (scripts/analysis/p3b_session_relax_diag.py:64-80)
   64| def _resolve_data_file(instrument: str, csv_override: str | None) -> str:
   65|     if csv_override:
   66|         p = Path(csv_override)
   67|         if not p.exists():
   68|             sys.exit(f"[ERROR] --csv path not found: {csv_override}")
   69|         return str(p)
   70|     candidates = [
   71|         _ROOT / "data" / f"{instrument}_M15.csv",
   72|         _ROOT / "data" / f"{instrument}_M15_2year.csv",
   73|         _ROOT / "data" / f"{instrument}_M15_2year.xlsx",
   74|         _ROOT / "data" / f"{instrument}_M15.xlsx",
   75|     ]
   76|     for c in candidates:
   77|         if c.exists():
   78|             return str(c)
   79|     checked = "\n  ".join(str(c) for c in candidates)
   80|     sys.exit(f"[ERROR] No data file found for {instrument}. Checked:\n  {checked}")

### scripts.analysis.p3b_session_relax_diag:_run_one  (scripts/analysis/p3b_session_relax_diag.py:126-152)
  126| def _run_one(crt_cfg, label: str):
  127|     """Run a single backtest and return (metrics, events_path)."""
  128|     cfg = BacktestConfig.from_prod_config(crt_config=crt_cfg, instrument=INSTRUMENT, pip_size=MultiInstrumentRunner.INSTRUMENT_PIP.get(INSTRUMENT, 0.0001), scorer_mode="calibrated", allow_router_crt_config=False, strategy_id="")
  129|     cfg.instrument = INSTRUMENT
  130|     cfg.pip_size   = MultiInstrumentRunner.INSTRUMENT_PIP.get(INSTRUMENT, 0.0001)
  131| 
  132|     loader = CandleLoader(CSV_PATH, INSTRUMENT)
  133|     runner = BacktestRunner(
  134|         cfg, csv_path=CSV_PATH,
  135|         overrides={"diagnostic": label, "instrument": INSTRUMENT},
  136|     )
  137| 
  138|     t0 = time.time()
  139|     metrics = runner.run(loader.stream(), loader.count(), OUTPUT_DIR)
  140|     elapsed = time.time() - t0
  141|     print(f"[P3b] {label} complete in {elapsed:.1f}s  "
  142|           f"({metrics.approved_trades} trades, pnl={metrics.total_pnl_rr_net:+.4f}R)")
  143| 
  144|     results_root = Path(OUTPUT_DIR)
  145|     candidates = sorted(
  146|         results_root.glob(f"run_*_{INSTRUMENT}/{INSTRUMENT}_events.jsonl"),
  147|         key=lambda p: p.stat().st_mtime,
  148|         reverse=True,
  149|     )
  150|     if not candidates:
  151|         sys.exit(f"[P3b] ERROR: events JSONL not found after {label}")
  152|     return metrics, candidates[0]

### scripts.analysis.p3b_session_relax_diag:_trans_counts  (scripts/analysis/p3b_session_relax_diag.py:179-184)
  179| def _trans_counts(ev_list):
  180|     return collections.Counter(
  181|         (e.get("state_from"), e.get("state_to"))
  182|         for e in ev_list if e.get("event") == "STATE_TRANSITION"
  183|         and "state_from" in e and "state_to" in e
  184|     )
STUBS (callees outside this flow - signature + first docstring line only)
- runtime.backtest_v2:CandleLoader.__init__  src/runtime/backtest_v2.py:998  `def __init__(self, filepath: str, instrument: str = "UNKNOWN"):`
- runtime.backtest_v2:BacktestRunner.__init__  src/runtime/backtest_v2.py:2388  `def __init__(self, bt_config: BacktestConfig, csv_path: str = None,`  - skip_features=True  — REFUSED since EPIC-84 A3b: the CRT engine reads three canonical
TRIVIAL (omitted, <= 4 lines): _tc

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.from_prod_config[33], ?.stream[2]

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


============================== PACKET D-0143 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0143 (tier D) - root scripts.analysis.p3c_zone_relax_diag:_resolve_data_file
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _resolve_data_file -> _record_tracking [i] -> _reset_stats [i] -> _process_zone_relax [i] -> _run_one [i] -> _trans_counts [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.p3c_zone_relax_diag:_resolve_data_file  (scripts/analysis/p3c_zone_relax_diag.py:68-84)
   68| def _resolve_data_file(instrument: str, csv_override: str | None) -> str:
   69|     if csv_override:
   70|         p = Path(csv_override)
   71|         if not p.exists():
   72|             sys.exit(f"[ERROR] --csv path not found: {csv_override}")
   73|         return str(p)
   74|     candidates = [
   75|         _ROOT / "data" / f"{instrument}_M15.csv",
   76|         _ROOT / "data" / f"{instrument}_M15_2year.csv",
   77|         _ROOT / "data" / f"{instrument}_M15_2year.xlsx",
   78|         _ROOT / "data" / f"{instrument}_M15.xlsx",
   79|     ]
   80|     for c in candidates:
   81|         if c.exists():
   82|             return str(c)
   83|     checked = "\n  ".join(str(c) for c in candidates)
   84|     sys.exit(f"[ERROR] No data file found for {instrument}. Checked:\n  {checked}")

### scripts.analysis.p3c_zone_relax_diag:_process_zone_relax  (scripts/analysis/p3c_zone_relax_diag.py:151-272)
  151| def _process_zone_relax(self, candle, htf_candle_id):
  152|     if not _zone_relax_active:
  153|         return _orig_process(self, candle, htf_candle_id)
  154| 
  155|     # Save state BEFORE calling original
  156|     # (includes sweep_event + displacement_candle — P3c.1 fix)
  157|     _saved = copy.deepcopy({
  158|         "current_state":        self.state.current_state,
  159|         "active_range":         self.state.active_range,
  160|         "retest_candle":        getattr(self.state, "retest_candle",        None),
  161|         "retest_candle_index":  getattr(self.state, "retest_candle_index",  0),
  162|         "sweep_event":          getattr(self.state, "sweep_event",          None),
  163|         "displacement_candle":  getattr(self.state, "displacement_candle",  None),
  164|         "direction":            self.state.direction,
  165|         "risk_score":           self.state.risk_score,
  166|         "cached_features":      self.state.cached_features,
  167|         "evaluating_soft_conf": self.state.evaluating_soft_conf,
  168|         "soft_conf_candles":    self.state.soft_conf_candles,
  169|     })
  170|     _last_reject_reason[0] = None
  171| 
  172|     action = _orig_process(self, candle, htf_candle_id)
  173| 
  174|     reason = _last_reject_reason[0] or ""
  175|     if not (action.get("action") == "FILTER_REJECTED" and
  176|             ("discount zone" in reason or "premium zone" in reason)):
  177|         return action
  178| 
  179|     # Guard: only zone-relax when the saved state was RETEST.
  180|     # If the engine was in EXECUTION state and still fired a zone reject
  181|     # (e.g. because a P3c-opened trade wasn't registered in the engine's
  182|     # trade tracker and EXECUTION logic fell through to entry re-evaluation),
  183|     # we must NOT re-open another trade. Restoring + executing from a non-RETEST
  184|     # saved state causes cascading duplicate trades (P3c.2 fix).
  185|     if _saved["current_state"] != CRTState.RETEST:
  186|         return action
  187| 
  188|     _stats["zone_blocked_original"] += 1
  189| 
  190|     rng   = _saved["active_range"]
  191|     ret_c = _saved["retest_candle"]
  192|     if rng is None or ret_c is None:
  193|         return action
  194| 
  195|     span = rng.h_ref - rng.l_ref
  196|     if span <= 0:
  197|         return action
  198| 
  199|     entry     = ret_c.close
  200|     entry_pct = (entry - rng.l_ref) / span
  201|     dir_long  = (_saved["direction"] == Direction.LONG)
  202| 
  203|     relaxed_pass = (
  204|         (dir_long  and entry_pct <= ZONE_RELAX_PCT) or
  205|         (not dir_long and entry_pct >= 1.0 - ZONE_RELAX_PCT)
  206|     )
  207| 
  208|     if not relaxed_pass:
  209|         _stats["zone_still_blocked"] += 1
  210|         return action
  211| 
  212|     # Restore state to RETEST (including sweep_event + displacement_candle)
  213|     self.state.current_state        = _saved["current_state"]
  214|     self.state.active_range         = _saved["active_range"]
  215|     self.state.retest_candle        = _saved["retest_candle"]
  216|     self.state.retest_candle_index  = _saved["retest_candle_index"]
  217|     self.state.sweep_event          = _saved["sweep_event"]
  218|     self.state.displacement_candle  = _saved["displacement_candle"]
  219|     self.state.direction            = _saved["direction"]
  220|     self.state.risk_score           = _saved["risk_score"]
  221|     self.state.cached_features      = _saved["cached_features"]
  222|     self.state.evaluating_soft_conf = _saved["evaluating_soft_conf"]
  223|     self.state.soft_conf_candles    = _saved["soft_conf_candles"]
  224| 
  225|     # Session check (preserve session filter)
  226|     _ts_time  = candle.timestamp.time()
  227|     _sess_name = "OFF_SESSION"
  228|     for _name, (_start, _end) in self.config.session_windows.items():
  229|         if _start <= _ts_time <= _end:
  230|             _sess_name = _name
  231|             break
  232|     if _sess_name not in self.config.allowed_sessions:
  233|         self.sm.reset_to_range(self.state, "off_session_filter_p3c", candle, self.ev_log)
  234|         self.ev_log.record(
  235|             "FILTER_REJECTED", candle,
  236|             reason=f"off_session:{_sess_name}",
  237|             metadata={"session_name": _sess_name, "via": "P3c_session_guard"},
  238|         )
  239|         action["action"] = "FILTER_REJECTED"
  240|         _stats["session_still_blocked"] += 1
  241|         return action
  242| 
  243|     # Proceed to execution
  244|     self.sm.try_retest_to_execution(self.state, candle, self.ev_log)
  245|     trade = self.executor.build_trade(self.state, self.risk)
  246| 
  247|     if trade:
  248|         self.executor.open_trade(trade, candle.timestamp)
  249|         self.state.active_trade = trade
  250|         self.ev_log.record(
  251|             "TRADE_OPENED", candle,
  252|             direction=trade.direction.value,
  253|             price=trade.entry_price,
  254|             metadata={
  255|                 "id":             trade.id,
  256|                 "sl":             trade.sl_price,
  257|                 "tp1":            trade.tp1_price,
  258|                 "tp2":            trade.tp2_price,
  259|                 "risk_pct":       trade.risk_pct,
  260|                 "via":            "P3c_zone_relax",
  261|                 "zone_pct":       round(entry_pct, 3),
  262|                 "zone_threshold": ZONE_RELAX_PCT,
  263|             },
  264|         )
  265|         action["action"]   = "TRADE_OPENED"
  266|         action["trade_id"] = trade.id
  267|         _stats["zone_admitted_relaxed"] += 1
  268|     else:
  269|         self.sm.reset_to_range(self.state, "build_trade_none_p3c", candle, self.ev_log)
  270|         action["action"] = "FILTER_REJECTED"
  271| 
  272|     return action

### scripts.analysis.p3c_zone_relax_diag:_run_one  (scripts/analysis/p3c_zone_relax_diag.py:291-319)
  291| def _run_one(label: str) -> tuple:
  292|     """Run a single backtest and return (metrics, events_path)."""
  293|     cfg = BacktestConfig.from_prod_config(crt_config=crt_cfg, instrument=INSTRUMENT, pip_size=MultiInstrumentRunner.INSTRUMENT_PIP.get(INSTRUMENT, 0.0001), scorer_mode="calibrated", allow_router_crt_config=False, strategy_id="")
  294|     cfg.instrument = INSTRUMENT
  295|     cfg.pip_size   = MultiInstrumentRunner.INSTRUMENT_PIP.get(INSTRUMENT, 0.0001)
  296| 
  297|     loader = CandleLoader(CSV_PATH, INSTRUMENT)
  298|     overrides_label = (f"P3c_zone_relax_{int(ZONE_RELAX_PCT*100)}pct"
  299|                        if "patched" in label.lower() else "P3c_baseline")
  300|     runner = BacktestRunner(
  301|         cfg, csv_path=CSV_PATH,
  302|         overrides={"diagnostic": overrides_label, "instrument": INSTRUMENT},
  303|     )
  304| 
  305|     t0 = time.time()
  306|     metrics = runner.run(loader.stream(), loader.count(), OUTPUT_DIR)
  307|     elapsed = time.time() - t0
  308|     print(f"[P3c] {label} complete in {elapsed:.1f}s  "
  309|           f"({metrics.approved_trades} trades, pnl={metrics.total_pnl_rr_net:+.4f}R)")
  310| 
  311|     results_root = Path(OUTPUT_DIR)
  312|     candidates = sorted(
  313|         results_root.glob(f"run_*_{INSTRUMENT}/{INSTRUMENT}_events.jsonl"),
  314|         key=lambda p: p.stat().st_mtime,
  315|         reverse=True,
  316|     )
  317|     if not candidates:
  318|         sys.exit(f"[P3c] ERROR: events JSONL not found after {label}")
  319|     return metrics, candidates[0]

### scripts.analysis.p3c_zone_relax_diag:_trans_counts  (scripts/analysis/p3c_zone_relax_diag.py:347-352)
  347| def _trans_counts(ev_list):
  348|     return collections.Counter(
  349|         (e.get("state_from"), e.get("state_to"))
  350|         for e in ev_list if e.get("event") == "STATE_TRANSITION"
  351|         and "state_from" in e and "state_to" in e
  352|     )
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.crt_engine_v2:StateMachine.reset_to_range  src/config_layer/crt_engine_v2.py:2022  `def reset_to_range(`
- config_layer.crt_engine_v2:StateMachine.try_retest_to_execution  src/config_layer/crt_engine_v2.py:2005  `def try_retest_to_execution(`
- config_layer.crt_engine_v2:ExecutionEngine.build_trade  src/config_layer/crt_engine_v2.py:2621  `def build_trade(`
- config_layer.crt_engine_v2:ExecutionEngine.open_trade  src/config_layer/crt_engine_v2.py:2767  `def open_trade(self, trade: Trade, timestamp: datetime) -> None:`
- runtime.backtest_v2:CandleLoader.__init__  src/runtime/backtest_v2.py:998  `def __init__(self, filepath: str, instrument: str = "UNKNOWN"):`
- runtime.backtest_v2:BacktestRunner.__init__  src/runtime/backtest_v2.py:2388  `def __init__(self, bt_config: BacktestConfig, csv_path: str = None,`  - skip_features=True  — REFUSED since EPIC-84 A3b: the CRT engine reads three canonical
TRIVIAL (omitted, <= 4 lines): _record_tracking, _reset_stats

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.from_prod_config[33], ?.record[3], ?.stream[2]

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


============================== PACKET D-0145 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0145 (tier D) - root scripts.analysis.phase1_duplicate_formula_identity_closure:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _closure_md -> _manifest [i]
- Called from: scripts.analysis.phase1_duplicate_formula_identity_closure:main

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.phase1_duplicate_formula_identity_closure:_closure_md  (scripts/analysis/phase1_duplicate_formula_identity_closure.py:292-351)
  292| def _closure_md(report: dict) -> str:
  293|     lines = [
  294|         f"# Phase-1 Duplicate Formula Identity Closure ({DATE})",
  295|         "",
  296|         f"**Status:** `{report['DUPLICATE_FORMULA_IDENTITY_PHASE_STATUS']}`",
  297|         "",
  298|         "## Input binding",
  299|         "",
  300|         f"- require_phase1_frozen_candidate: **{report['require_phase1_frozen_candidate']}**",
  301|         f"- path: `{report['corpus']['physical_path']}`",
  302|         f"- sha256: `{report['corpus']['sha256']}`",
  303|         f"- rows: {report['corpus']['rows']}",
  304|         f"- corpus promoted: **false**",
  305|         "",
  306|         "## Families closed",
  307|         "",
  308|     ]
  309|     for f in report["families_closed"]:
  310|         lines.append(f"- {f}")
  311|     lines += [
  312|         "",
  313|         f"Identity count: **{report['identity_count']}**",
  314|         "",
  315|         "## Exact duplicates removed from governed authority",
  316|         "",
  317|     ]
  318|     for x in report["exact_duplicates_removed_from_governed_authority"]:
  319|         lines.append(f"- {x}")
  320|     lines += [
  321|         "",
  322|         "## Ambiguous names eliminated",
  323|         "",
  324|     ]
  325|     for x in report["ambiguous_names_eliminated_from_governed_lookup"]:
  326|         lines.append(f"- {x}")
  327|     lines += [
  328|         "",
  329|         "## Flags",
  330|         "",
  331|         "```",
  332|         json.dumps(report["flags"], indent=2),
  333|         "```",
  334|         "",
  335|         "## What this does not prove",
  336|         "",
  337|         "- PIT/lookahead correctness is not closed",
  338|         "- All canonical formulas are not yet audited",
  339|         "- Full FeaturePipeline correctness is not proven",
  340|         "- Batch/runtime/live parity is not proven",
  341|         "- Model training lineage is not recovered",
  342|         "- Model compatibility is not evaluated",
  343|         "- No retraining performed",
  344|         "- No economic claims",
  345|         "",
  346|         "## Next exact step",
  347|         "",
  348|         "STOP FOR USER REVIEW. Do not begin PIT/lookahead remediation automatically.",
  349|         "",
  350|     ]
  351|     return "\n".join(lines)

### scripts.analysis.phase1_duplicate_formula_identity_closure:_manifest  (scripts/analysis/phase1_duplicate_formula_identity_closure.py:268-289)
  268| def _manifest(hashes: dict) -> dict:
  269|     return {
  270|         "artifact": "phase1_duplicate_formula_identity_manifest",
  271|         "date": DATE,
  272|         "DUPLICATE_FORMULA_IDENTITY_PHASE_STATUS": "COMPLETE",
  273|         "PIT_REMEDIATION_STARTED": False,
  274|         "MODEL_LINEAGE_STARTED": False,
  275|         "MODEL_COMPATIBILITY_EVALUATED": False,
  276|         "RETRAINING_PERFORMED": False,
  277|         "ECONOMIC_CLAIMS_ALLOWED": False,
  278|         "MODEL_ENABLEMENT_CHANGED": False,
  279|         "MODEL_ARTIFACTS_CHANGED": False,
  280|         "artifact_sha256": hashes,
  281|         "production_code_changes": [
  282|             "src/features/feature_pipeline.py",
  283|             "src/features/candle_math.py",
  284|             "src/features/feature_identity.py",
  285|             "src/runtime/live_engine_hook.py",
  286|             "configs/formulas/market_ontology.yaml",
  287|         ],
  288|         "registry_path": str(REG_PATH.relative_to(ROOT)).replace("\\", "/"),
  289|     }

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


============================== PACKET D-0147 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0147 (tier D) - root scripts.analysis.phase1_resolver_replay_evidence:main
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
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _tb_to_long_short -> _net_r -> _scoreboard_row [i] -> _call_case [i] -> _print_scoreboard [i] -> _score_entries [i] -> _engine_atlas_entries [i] -> _git_provenance [i]
- Called from: scripts.analysis.phase1_resolver_replay_evidence:_legacy_engine_shadow_main, scripts.analysis.phase1_resolver_replay_evidence:main

CODE (only these functions are under review; STUBS are context only)
### scripts.analysis.phase1_resolver_replay_evidence:_tb_to_long_short  (scripts/analysis/phase1_resolver_replay_evidence.py:190-201)
  190| def _tb_to_long_short(tb: Any) -> Optional[str]:
  191|     try:
  192|         v = float(tb)
  193|     except (TypeError, ValueError):
  194|         return None
  195|     if math.isnan(v):
  196|         return None
  197|     if v > 0:
  198|         return "LONG"
  199|     if v < 0:
  200|         return "SHORT"
  201|     return None

### scripts.analysis.phase1_resolver_replay_evidence:_net_r  (scripts/analysis/phase1_resolver_replay_evidence.py:477-484)
  477| def _net_r(
  478|     corpus: list[dict],
  479|     bar_index: int,
  480|     direction: str,
  481|     atr: float,
  482|     cost_model: ComponentCostModel,
  483| ) -> Optional[float]:
  484|     return _net_r_shared(corpus, bar_index, direction, atr, cost_model, HORIZON)

### scripts.analysis.phase1_resolver_replay_evidence:_scoreboard_row  (scripts/analysis/phase1_resolver_replay_evidence.py:458-472)
  458| def _scoreboard_row(
  459|     name: str,
  460|     net_rs: list[float],
  461|     *,
  462|     n_universe: int,
  463|     n_eligible: int,
  464| ) -> dict:
  465|     return _scoreboard_row_shared(
  466|         name,
  467|         net_rs,
  468|         n_universe=n_universe,
  469|         n_eligible=n_eligible,
  470|         min_n_label=MIN_N_LABEL,
  471|         pf_cap=PF_CAP,
  472|     )

### scripts.analysis.phase1_resolver_replay_evidence:_call_case  (scripts/analysis/phase1_resolver_replay_evidence.py:489-523)
  489| def _call_case(mem: dict, tb: dict, al: dict) -> dict:
  490|     """Cases A–D on expectancy only (standing contract). None expectancy → treat as not > control."""
  491|     e_m = mem.get("expectancy")
  492|     e_t = tb.get("expectancy")
  493|     e_c = al.get("expectancy")
  494|     if e_c is None:
  495|         return {
  496|             "case": "D",
  497|             "reason": "Always-Long expectancy unavailable; cannot adjudicate A–C → Case D by null-control rule.",
  498|             "rubric": CASES_RUBRIC["D"],
  499|         }
  500|     mem_beats = e_m is not None and e_m > e_c
  501|     tb_beats = e_t is not None and e_t > e_c
  502|     if mem_beats and not tb_beats:
  503|         case = "A"
  504|     elif tb_beats and not mem_beats:
  505|         case = "B"
  506|     elif mem_beats and tb_beats:
  507|         case = "C"
  508|     else:
  509|         case = "D"
  510|     return {
  511|         "case": case,
  512|         "memory_expectancy": e_m,
  513|         "trendbias_expectancy": e_t,
  514|         "always_long_expectancy": e_c,
  515|         "memory_beats_control": mem_beats,
  516|         "trendbias_beats_control": tb_beats,
  517|         "rubric": CASES_RUBRIC[case],
  518|         "note": (
  519|             "Case call is interpretive only on this frozen object. "
  520|             "economic_claims_allowed=false. No promotion. "
  521|             "Engine-Atlas is a fourth directional source on the scoreboard, not a Case letter."
  522|         ),
  523|     }

### scripts.analysis.phase1_resolver_replay_evidence:_print_scoreboard  (scripts/analysis/phase1_resolver_replay_evidence.py:898-911)
  898| def _print_scoreboard(rows: list[dict], run_id: str, case_call: dict) -> None:
  899|     print(f"\nrun_id: {run_id}")
  900|     print("=== SCOREBOARD (Phase-1 · ENTRY · H20 · SEM-015 TIMEOUT) ===")
  901|     print(f"{'arm':22s} {'n':>5s} {'cov%':>10s} {'E':>10s} {'PF':>8s} {'WR':>8s} {'power':>12s}")
  902|     for row in rows:
  903|         e = f"{row['expectancy']:+.4f}" if row["expectancy"] is not None else "   n/a"
  904|         pf = f"{row['PF']:.3f}" if row["PF"] is not None else "  n/a"
  905|         wr = f"{100 * row['win_rate']:.1f}%" if row["win_rate"] is not None else "  n/a"
  906|         print(
  907|             f"{row['arm']:22s} {row['n']:5d} {row['coverage_pct']:9.4f}% "
  908|             f"{e:>10s} {pf:>8s} {wr:>8s} {row['power']:>12s}"
  909|         )
  910|     print(f"\nCase call (Memory/TrendBias vs Always-Long): {case_call['case']} — {case_call['rubric']}")
  911|     print("DESCRIPTIVE ONLY — economic_claims_allowed=false — no promotion.")

### scripts.analysis.phase1_resolver_replay_evidence:_score_entries  (scripts/analysis/phase1_resolver_replay_evidence.py:746-774)
  746| def _score_entries(
  747|     entries: list[dict],
  748|     *,
  749|     direction_key: str,
  750|     atr_key: str,
  751|     corpus: list[dict],
  752|     cost_model: ComponentCostModel,
  753|     skip_key: str,
  754| ) -> tuple[list[float], int]:
  755|     nets: list[float] = []
  756|     n_eligible = 0
  757|     for ep in entries:
  758|         d = ep.get(direction_key)
  759|         if d not in ("LONG", "SHORT"):
  760|             ep[skip_key] = "no_direction"
  761|             continue
  762|         n_eligible += 1
  763|         atr = ep.get(atr_key)
  764|         if not atr or float(atr) <= 0:
  765|             ep[skip_key] = "no_atr"
  766|             continue
  767|         net = _net_r(corpus, int(ep["bar_index"]), d, float(atr), cost_model)
  768|         if net is None:
  769|             ep[skip_key] = "horizon_truncated"
  770|             continue
  771|         ep[skip_key] = None
  772|         ep["net_R"] = net
  773|         nets.append(net)
  774|     return nets, n_eligible

### scripts.analysis.phase1_resolver_replay_evidence:_engine_atlas_entries  (scripts/analysis/phase1_resolver_replay_evidence.py:710-743)
  710| def _engine_atlas_entries(atlas_dir: Path) -> list[dict]:
  711|     import pyarrow.parquet as pq
  712| 
  713|     dec_path = atlas_dir / "transition_decision.parquet"
  714|     env_path = atlas_dir / "envelope_bar.parquet"
  715|     if not dec_path.is_file():
  716|         raise FileNotFoundError(f"atlas missing {dec_path}")
  717|     dec = pq.read_table(dec_path).to_pylist()
  718|     atr_by_bar = {}
  719|     if env_path.is_file():
  720|         atr_by_bar = {
  721|             b["bar_index"]: b["live_atr"]
  722|             for b in pq.read_table(env_path).to_pylist()
  723|             if b.get("live_atr")
  724|         }
  725|     out = []
  726|     for d in dec:
  727|         if d.get("to_state") != "EXPANSION":
  728|             continue
  729|         if d.get("is_self_transition"):
  730|             continue
  731|         direction = d.get("direction")
  732|         if direction not in ("LONG", "SHORT"):
  733|             continue
  734|         out.append(
  735|             {
  736|                 "bar_index": int(d["bar_index"]),
  737|                 "direction": direction,
  738|                 "from_state": d.get("from_state"),
  739|                 "live_atr": atr_by_bar.get(d["bar_index"]),
  740|                 "episode_id": d.get("episode_id"),
  741|             }
  742|         )
  743|     return out

### scripts.analysis.phase1_resolver_replay_evidence:_git_provenance  (scripts/analysis/phase1_resolver_replay_evidence.py:160-175)
  160| def _git_provenance() -> dict:
  161|     try:
  162|         sha = subprocess.check_output(
  163|             ["git", "rev-parse", "HEAD"], cwd=str(_ROOT), text=True
  164|         ).strip()
  165|     except Exception:
  166|         sha = None
  167|     try:
  168|         dirty = bool(
  169|             subprocess.check_output(
  170|                 ["git", "status", "--porcelain"], cwd=str(_ROOT), text=True
  171|             ).strip()
  172|         )
  173|     except Exception:
  174|         dirty = None
  175|     return {"git_sha": sha, "tree_dirty": dirty}
STUBS (callees outside this flow - signature + first docstring line only)
- research.probes.costs_path:net_r  src/research/probes/costs_path.py:29  `def net_r(`
- research.probes.scoreboard:scoreboard_row  src/research/probes/scoreboard.py:15  `def scoreboard_row(`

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

