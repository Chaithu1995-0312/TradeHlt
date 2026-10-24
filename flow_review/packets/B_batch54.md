
============================== PACKET B-0056 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0056 (tier B) - root governance.module_attribution:ModuleAttributionRegistry.validate_all
- Intended behaviour (spec):
  [governance.module_attribution] (authority: src/governance/module_attribution.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Module attribution registry core — governance-surface ownership for every ``src/`` module.
  - Sibling of :mod:`governance.script_registry` (which does the same job for runnable paths and sits at 371/371). The denominator here is ``src/**/*.py``; the claim this registry supports is:
  - 100% ATTRIBUTED = every src/ module is claimed by exactly one surface.
  - That is deliberately **not** "every surface is CLOSED". Statuses stay honestly mixed and advance only through the Closure & Authority Index (``docs/governance/closure_authority_index.json``), never through this ledger.
  - Inventory/governance authority only — grants no production, activation, or economic authority (CLAUDE.md §6.5). Never import from the trading spine (engine_runner / live_engine_hook / backtest_v2).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): ModuleAttributionRegistry.validate_all -> load_surface_ids -> validate_record -> mod_num -> utc_now [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### governance.module_attribution:ModuleAttributionRegistry.validate_all  (src/governance/module_attribution.py:214-230)
  214|     def validate_all(self, *, surface_ids: Optional[set[str]] = None) -> list[str]:
  215|         known = surface_ids if surface_ids is not None else load_surface_ids()
  216|         errors: list[str] = []
  217|         seen_ids: set[str] = set()
  218|         seen_paths: set[str] = set()
  219|         for rec in self._records:
  220|             errors.extend(validate_record(rec, surface_ids=known))
  221|             rid = rec.get("id")
  222|             if rid in seen_ids:
  223|                 errors.append(f"duplicate id: {rid}")
  224|             seen_ids.add(rid)
  225|             path = normalize_posix(rec.get("module_path", ""))
  226|             if path in seen_paths:
  227|                 # This is the invariant that makes the percentage well-defined.
  228|                 errors.append(f"module claimed more than once: {path}")
  229|             seen_paths.add(path)
  230|         return errors

### governance.module_attribution:validate_record  (src/governance/module_attribution.py:233-275)
  233| def validate_record(rec: dict, *, surface_ids: Optional[set[str]] = None) -> list[str]:
  234|     """Field-level validation for one ledger row."""
  235|     errors: list[str] = []
  236|     rid = rec.get("id", "<no id>")
  237| 
  238|     for field in _REQUIRED_FIELDS:
  239|         if field not in rec:
  240|             errors.append(f"{rid}: missing required field {field!r}")
  241| 
  242|     try:
  243|         mod_num(rec.get("id", ""))
  244|     except ValueError as exc:
  245|         errors.append(f"{rid}: {exc}")
  246| 
  247|     for field in _LIST_FIELDS:
  248|         if field in rec and not isinstance(rec[field], list):
  249|             errors.append(f"{rid}: {field!r} must be a list")
  250| 
  251|     if rec.get("regime") not in REGIME_ENUM:
  252|         errors.append(f"{rid}: regime {rec.get('regime')!r} not in REGIME_ENUM")
  253|     if rec.get("grade") not in GRADE_ENUM:
  254|         errors.append(f"{rid}: grade {rec.get('grade')!r} not in GRADE_ENUM")
  255|     if rec.get("reachability") not in REACHABILITY_ENUM:
  256|         errors.append(f"{rid}: reachability {rec.get('reachability')!r} not in REACHABILITY_ENUM")
  257|     if not isinstance(rec.get("economically_validated"), bool):
  258|         errors.append(f"{rid}: economically_validated must be a bool")
  259|     if rec.get("authority") != AUTHORITY:
  260|         errors.append(f"{rid}: authority must be pinned to {AUTHORITY!r}")
  261| 
  262|     owner = rec.get("owner_surface")
  263|     if owner != UNATTRIBUTED and surface_ids is not None and owner not in surface_ids:
  264|         errors.append(
  265|             f"{rid}: owner_surface {owner!r} is not a surface_id in closure_authority_index.json"
  266|         )
  267| 
  268|     # participates_in is informational only and must never be read as ownership
  269|     # (CLOSURE IS BOUNDARY-SCOPED AND NON-TRANSITIVE).
  270|     if surface_ids is not None:
  271|         for sid in rec.get("participates_in", []) or []:
  272|             if sid not in surface_ids:
  273|                 errors.append(f"{rid}: participates_in {sid!r} is not a known surface_id")
  274| 
  275|     return errors
STUBS (callees outside this flow - signature + first docstring line only)
- governance.script_registry:normalize_posix  src/governance/script_registry.py:89  `def normalize_posix(path: str | Path) -> str:`  - Repo-relative POSIX path (forward slashes, no leading ./).
TRIVIAL (omitted, <= 4 lines): load_surface_ids, mod_num, utc_now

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


============================== PACKET B-0057 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0057 (tier B) - root governance.module_census:discover_modules
- Intended behaviour (spec):
  [governance.module_census] (authority: src/governance/module_census.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Module attribution census core — discovery + path-stable stub merge for ``src/**/*.py``.
  - Mirrors :mod:`governance.script_census` (SITS) one-for-one; the CLI wrapper is thin at ``scripts/analysis/module_census.py``. Stdlib-only by design: the ratchet this feeds is a CI floor and must never fail for environment reasons (no pandas / openpyxl).
  - Inventory authority only — never import from the trading spine.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): discover_modules -> _is_excluded -> package_of -> default_regime -> census_report [i]
- Called from: scripts.analysis.module_census:main

CODE (only these functions are under review; STUBS are context only)
### governance.module_census:discover_modules  (src/governance/module_census.py:128-150)
  128| def discover_modules(repo_root: Path | None = None) -> list[DiscoveredModule]:
  129|     """Walk every ``src/**/*.py``. This set is the closure denominator."""
  130|     root = (repo_root or _REPO_ROOT).resolve()
  131|     src_dir = root / "src"
  132|     found: list[DiscoveredModule] = []
  133|     if not src_dir.is_dir():
  134|         return found
  135| 
  136|     for path in sorted(src_dir.rglob("*.py")):
  137|         if _is_excluded(path):
  138|             continue
  139|         rel = normalize_posix(path.relative_to(root))
  140|         found.append(
  141|             DiscoveredModule(
  142|                 path=rel,
  143|                 package=package_of(rel),
  144|                 is_package_init=path.name == "__init__.py",
  145|                 suggested_regime=default_regime(rel),
  146|             )
  147|         )
  148| 
  149|     by_path = {f.path: f for f in found}
  150|     return [by_path[k] for k in sorted(by_path)]

### governance.module_census:package_of  (src/governance/module_census.py:112-117)
  112| def package_of(rel_posix: str) -> str:
  113|     """Top-level package under src/. Returns "" for src/__init__.py."""
  114|     parts = normalize_posix(rel_posix).split("/")
  115|     if len(parts) < 3:  # src/<file>.py
  116|         return ""
  117|     return parts[1]

### governance.module_census:default_regime  (src/governance/module_census.py:120-125)
  120| def default_regime(rel_posix: str) -> str:
  121|     pkg = package_of(rel_posix)
  122|     if not pkg:  # src/__init__.py — the package root marker itself
  123|         return "PLATFORM"
  124|     regime = PACKAGE_REGIME.get(pkg, "UNKNOWN")
  125|     return regime if regime in REGIME_ENUM else "UNKNOWN"

### governance.module_census:census_report  (src/governance/module_census.py:222-242)
  222| def census_report(discovered: list[DiscoveredModule]) -> dict:
  223|     by_regime: dict[str, int] = {}
  224|     by_package: dict[str, int] = {}
  225|     inits = 0
  226|     for f in discovered:
  227|         by_regime[f.suggested_regime] = by_regime.get(f.suggested_regime, 0) + 1
  228|         key = f.package or "<src root>"
  229|         by_package[key] = by_package.get(key, 0) + 1
  230|         if f.is_package_init:
  231|             inits += 1
  232|     return {
  233|         "total": len(discovered),
  234|         "by_suggested_regime": dict(sorted(by_regime.items())),
  235|         "by_package": dict(sorted(by_package.items())),
  236|         "package_init_count": inits,
  237|         "unattributed_sentinel": UNATTRIBUTED,
  238|         "note": (
  239|             "suggested_regime is a package heuristic seeded onto NEW stub rows only; "
  240|             "owner_surface is never set by the census and requires an overlay"
  241|         ),
  242|     }
STUBS (callees outside this flow - signature + first docstring line only)
- governance.script_registry:normalize_posix  src/governance/script_registry.py:89  `def normalize_posix(path: str | Path) -> str:`  - Repo-relative POSIX path (forward slashes, no leading ./).
TRIVIAL (omitted, <= 4 lines): _is_excluded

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


============================== PACKET B-0058 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0058 (tier B) - root governance.module_census:write_stubs
- Intended behaviour (spec):
  [governance.module_attribution] (authority: src/governance/module_attribution.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Module attribution registry core — governance-surface ownership for every ``src/`` module.
  - Sibling of :mod:`governance.script_registry` (which does the same job for runnable paths and sits at 371/371). The denominator here is ``src/**/*.py``; the claim this registry supports is:
  - 100% ATTRIBUTED = every src/ module is claimed by exactly one surface.
  - That is deliberately **not** "every surface is CLOSED". Statuses stay honestly mixed and advance only through the Closure & Authority Index (``docs/governance/closure_authority_index.json``), never through this ledger.
  - Inventory/governance authority only — grants no production, activation, or economic authority (CLAUDE.md §6.5). Never import from the trading spine (engine_runner / live_engine_hook / backtest_v2).
  [governance.module_census] (authority: src/governance/module_census.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Module attribution census core — discovery + path-stable stub merge for ``src/**/*.py``.
  - Mirrors :mod:`governance.script_census` (SITS) one-for-one; the CLI wrapper is thin at ``scripts/analysis/module_census.py``. Stdlib-only by design: the ratchet this feeds is a CI floor and must never fail for environment reasons (no pandas / openpyxl).
  - Inventory authority only — never import from the trading spine.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): write_stubs -> new_stub_record
- Called from: scripts.analysis.module_census:main

CODE (only these functions are under review; STUBS are context only)
### governance.module_census:write_stubs  (src/governance/module_census.py:153-219)
  153| def write_stubs(
  154|     out_path: Path,
  155|     discovered: Iterable[DiscoveredModule],
  156|     *,
  157|     timestamp: str = DEFAULT_STUB_TS,
  158| ) -> list[dict]:
  159|     """Path-stable merge: MOD ids are never reassigned; max+1 only for genuinely new paths.
  160| 
  161|     Rows whose module_path has vanished from disk are retained (never silently dropped) so
  162|     the deletion shows up as ``missing_on_disk`` in coverage rather than disappearing.
  163|     """
  164|     out_path = Path(out_path)
  165|     existing_by_path: dict[str, dict] = {}
  166|     if out_path.exists():
  167|         with out_path.open("r", encoding="utf-8") as fh:
  168|             for line in fh:
  169|                 line = line.strip()
  170|                 if not line:
  171|                     continue
  172|                 rec = json.loads(line)
  173|                 p = normalize_posix(rec.get("module_path", ""))
  174|                 if p:
  175|                     existing_by_path[p] = rec
  176| 
  177|     max_n = 0
  178|     for rec in existing_by_path.values():
  179|         rid = rec.get("id", "")
  180|         if isinstance(rid, str) and rid.startswith("MOD-"):
  181|             try:
  182|                 max_n = max(max_n, int(rid.split("-", 1)[1]))
  183|             except ValueError:
  184|                 continue
  185| 
  186|     out: list[dict] = []
  187|     seen_paths: set[str] = set()
  188| 
  189|     for f in sorted(discovered, key=lambda x: x.path):
  190|         path = normalize_posix(f.path)
  191|         seen_paths.add(path)
  192|         if path in existing_by_path:
  193|             # Census owns module_path only; every attribution field is overlay-owned.
  194|             rec = dict(existing_by_path[path])
  195|             rec["module_path"] = path
  196|             out.append(rec)
  197|         else:
  198|             max_n += 1
  199|             out.append(
  200|                 new_stub_record(
  201|                     module_id=f"MOD-{max_n:04d}",
  202|                     module_path=path,
  203|                     regime=f.suggested_regime,
  204|                     reachability="UNKNOWN",
  205|                     timestamp=timestamp,
  206|                     notes="AUTO_STUB — regime is a package heuristic; owner_surface needs an overlay",
  207|                 )
  208|             )
  209| 
  210|     for path, rec in existing_by_path.items():
  211|         if path not in seen_paths:
  212|             out.append(dict(rec))
  213| 
  214|     out.sort(key=lambda r: r["id"])
  215|     out_path.parent.mkdir(parents=True, exist_ok=True)
  216|     with out_path.open("w", encoding="utf-8") as fh:
  217|         for rec in out:
  218|             fh.write(json.dumps(rec, ensure_ascii=False, sort_keys=True) + "\n")
  219|     return out

### governance.module_attribution:new_stub_record  (src/governance/module_attribution.py:104-130)
  104| def new_stub_record(
  105|     *,
  106|     module_id: str,
  107|     module_path: str,
  108|     regime: str = "UNKNOWN",
  109|     reachability: str = "UNKNOWN",
  110|     timestamp: str,
  111|     notes: str = "",
  112| ) -> dict:
  113|     """Auto-stub row: attributed to nobody until an overlay claims it."""
  114|     return {
  115|         "id": module_id,
  116|         "module_path": normalize_posix(module_path),
  117|         "owner_surface": UNATTRIBUTED,
  118|         "participates_in": [],
  119|         "regime": regime,
  120|         "grade": "G0_ATTRIBUTED",
  121|         "reachability": reachability,
  122|         # Per user ruling: carried per-module so a green coverage % can never be read as
  123|         # soundness. Advances only with a named authoritative artifact, never in bulk.
  124|         "economically_validated": False,
  125|         "evidence": [],
  126|         "created": timestamp,
  127|         "last_validated": timestamp,
  128|         "notes": notes,
  129|         "authority": AUTHORITY,
  130|     }
STUBS (callees outside this flow - signature + first docstring line only)
- governance.script_registry:normalize_posix  src/governance/script_registry.py:89  `def normalize_posix(path: str | Path) -> str:`  - Repo-relative POSIX path (forward slashes, no leading ./).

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


============================== PACKET B-0059 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0059 (tier B) - root governance.multi_strategy_validator:MultiStrategyValidator.from_prod_config
- Intended behaviour (spec):
  [governance.multi_strategy_validator] (authority: src/governance/multi_strategy_validator.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - multi_strategy_validator.py ================================================================================ MultiStrategyValidator — governance ValidationReport for the 10-strategy system.
  - Runs StrategyBacktester across all supplied CSV instruments, applies quality gates, and returns a ValidationReport dict compatible with: - PromotionManager.promote_from_report() - PromotionManager._execute_promotion()
  - Hard gates (any failure → REJECT) ----------------------------------- 1. min_strategy_trades: each strategy must have >= 5 trades 2. min_portfolio_win_rate: portfolio-weighted win rate >= 0.30 3. max_portfolio_drawdown_inr: worst per-strategy drawdown <= 75,000 INR
  - Soft gates (logged as warnings, do not block) ---------------------------------------------- - Any single strategy win_rate < 0.30 → warning - profit_factor < 1.0 for any strategy → warning - timeout_count > 50% of trades for any strategy → warning
  - Usage ----- validator = MultiStrategyValidator() report = validator.validate( csv_paths={"EURUSD": "data/EURUSD_M15.csv", ...}, config_id="v2_multi_2026_04_strategies", ) # write report to disk and pass to PromotionManager.promote_from_report()
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): MultiStrategyValidator.from_prod_config -> MultiStrategyValidator.__init__ [i]
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-111: `_pct` meant percent in some consumers and a fraction in others, live sized at half the backtest risk, and the multi-strategy drawdown gate 

CODE (only these functions are under review; STUBS are context only)
### governance.multi_strategy_validator:MultiStrategyValidator.from_prod_config  (src/governance/multi_strategy_validator.py:76-102)
   76|     def from_prod_config(cls) -> "MultiStrategyValidator":
   77|         """Production constructor — fail-fast. Strict-reads every hard-gate threshold from the
   78|         ``multi_strategy_validator`` section; a missing section or key raises (§6.5 A1).
   79| 
   80|         The keyword signature below is deliberately preserved: it is the test seam
   81|         (tests/test_sprint7_governance.py constructs with explicit overrides)."""
   82|         from config_layer.production_config import get_prod_section
   83|         section = get_prod_section("multi_strategy_validator")
   84|         if not isinstance(section, dict):
   85|             raise KeyError(
   86|                 "Required config section 'multi_strategy_validator' missing. Add it to the "
   87|                 "production config (config-first doctrine: no silent defaults)."
   88|             )
   89|         for key in cls._REQUIRED_KEYS:
   90|             if key not in section:
   91|                 raise KeyError(
   92|                     f"Required config key '{key}' missing from 'multi_strategy_validator' "
   93|                     f"section. Add it to the production config (config-first doctrine: no "
   94|                     f"silent defaults)."
   95|                 )
   96|         return cls(
   97|             min_strategy_trades=int(section["min_strategy_trades"]),
   98|             min_portfolio_win_rate=float(section["min_portfolio_win_rate"]),
   99|             max_portfolio_drawdown=float(section["max_portfolio_drawdown"]),
  100|             warmup=int(section["warmup"]),
  101|             max_forward_candles=int(section["max_forward_candles"]),
  102|         )

### governance.multi_strategy_validator:MultiStrategyValidator.__init__  (src/governance/multi_strategy_validator.py:104-120)
  104|     def __init__(
  105|         self,
  106|         # Two-tier: these module-constant defaults are the TEST / programmatic seam; the live
  107|         # path supplies every knob via from_prod_config (fail-fast, no silent config default).
  108|         # warmup / max_forward_candles were bare literals here until 2026-09-18 — undeclared,
  109|         # so config_reachability could not see them at all.
  110|         min_strategy_trades: int   = _MIN_STRATEGY_TRADES,
  111|         min_portfolio_win_rate: float = _MIN_PORTFOLIO_WIN_RATE,
  112|         max_portfolio_drawdown: float = _MAX_PORTFOLIO_DRAWDOWN,
  113|         warmup: int = _WARMUP_CANDLES,
  114|         max_forward_candles: int = _MAX_FORWARD_CANDLES,
  115|     ) -> None:
  116|         self._min_trades    = min_strategy_trades
  117|         self._min_wr        = min_portfolio_win_rate
  118|         self._max_dd        = max_portfolio_drawdown
  119|         self._warmup        = warmup
  120|         self._max_fwd       = max_forward_candles
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.production_config:get_prod_section  src/config_layer/production_config.py:490  `def get_prod_section(section: str, version: Optional[str] = None) -> dict:`  - Return a raw dict section from the production config JSON.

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


============================== PACKET B-0060 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0060 (tier B) - root governance.multi_strategy_validator:MultiStrategyValidator.validate
- Intended behaviour (spec):
  [governance.multi_strategy_validator] (authority: src/governance/multi_strategy_validator.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - multi_strategy_validator.py ================================================================================ MultiStrategyValidator — governance ValidationReport for the 10-strategy system.
  - Runs StrategyBacktester across all supplied CSV instruments, applies quality gates, and returns a ValidationReport dict compatible with: - PromotionManager.promote_from_report() - PromotionManager._execute_promotion()
  - Hard gates (any failure → REJECT) ----------------------------------- 1. min_strategy_trades: each strategy must have >= 5 trades 2. min_portfolio_win_rate: portfolio-weighted win rate >= 0.30 3. max_portfolio_drawdown_inr: worst per-strategy drawdown <= 75,000 INR
  - Soft gates (logged as warnings, do not block) ---------------------------------------------- - Any single strategy win_rate < 0.30 → warning - profit_factor < 1.0 for any strategy → warning - timeout_count > 50% of trades for any strategy → warning
  - Usage ----- validator = MultiStrategyValidator() report = validator.validate( csv_paths={"EURUSD": "data/EURUSD_M15.csv", ...}, config_id="v2_multi_2026_04_strategies", ) # write report to disk and pass to PromotionManager.promote_from_report()
  [governance.strategy_backtest] (authority: src/governance/strategy_backtest.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - strategy_backtest.py ================================================================================ StrategyBacktester — per-strategy historical performance measurement.
  - Loads M15 OHLCV CSV data, runs the FeaturePipeline to derive indicators, then simulates each of the 10 strategies candle-by-candle. Trades are forward- simulated: for each BUY/SELL signal the next max_forward_candles bars are scanned to see if price hits TP (win) or SL (loss) first.
  - Returns per-strategy metrics compatible with MultiStrategyValidator and the governance ValidationReport format.
  - Usage ----- from governance.strategy_backtest import StrategyBacktester
  - bt = StrategyBacktester(pair="EURUSD", timeframe="M15") results = bt.run("data/EURUSD_M15.csv") # results: {strategy_id: StrategyMetrics}
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): MultiStrategyValidator.validate -> MultiStrategyValidator._reject -> StrategyBacktester.__init__ -> MultiStrategyValidator._instrument_score -> MultiStrategyValidator._portfolio_win_rate
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-111: `_pct` meant percent in some consumers and a fraction in others, live sized at half the backtest risk, and the multi-strategy drawdown gate 
- F-118: Candle-pattern observations (pin / hammer / shooting star / doji variants / engulfing / inside bar / compression / rejection intensity) are 

CODE (only these functions are under review; STUBS are context only)
### governance.multi_strategy_validator:MultiStrategyValidator.validate  (src/governance/multi_strategy_validator.py:122-267)
  122|     def validate(
  123|         self,
  124|         csv_paths: Dict[str, str],
  125|         config_id: str = "multi_strategy_v2",
  126|     ) -> dict:
  127|         """
  128|         Run backtest validation across all instruments.
  129| 
  130|         Parameters
  131|         ----------
  132|         csv_paths : dict
  133|             {"EURUSD": "data/EURUSD_M15.csv", ...}
  134|         config_id : str
  135|             Label for this validation run.
  136| 
  137|         Returns
  138|         -------
  139|         dict
  140|             ValidationReport compatible with PromotionManager.promote_from_report().
  141|         """
  142|         if not csv_paths:
  143|             return self._reject(config_id, hard_failures=["No CSV paths provided."])
  144| 
  145|         hard_failures: list[str] = []
  146|         warnings:      list[str] = []
  147| 
  148|         # ── Per-instrument backtest ────────────────────────────────────────────
  149|         per_instrument: dict = {}
  150|         all_metrics:    dict = {}   # {instrument: {sid: StrategyMetrics}}
  151| 
  152|         for instrument, csv_path in csv_paths.items():
  153|             if not Path(csv_path).exists():
  154|                 hard_failures.append(f"CSV not found: {csv_path}")
  155|                 continue
  156| 
  157|             bt = StrategyBacktester(
  158|                 pair=instrument, timeframe="M15",
  159|                 warmup=self._warmup,
  160|                 max_forward_candles=self._max_fwd,
  161|             )
  162|             metrics = bt.run(csv_path)
  163|             if not metrics:
  164|                 hard_failures.append(f"Backtest produced no results for {instrument}.")
  165|                 continue
  166| 
  167|             all_metrics[instrument] = metrics
  168|             inst_score = self._instrument_score(metrics)
  169|             per_instrument[instrument] = {
  170|                 "score":         inst_score,
  171|                 "strategy_results": {sid: m.to_dict() for sid, m in metrics.items()},
  172|                 "trades":        sum(m.trade_count for m in metrics.values()),
  173|                 "win_rate":      self._portfolio_win_rate(metrics),
  174|                 "max_drawdown":  max(m.max_drawdown for m in metrics.values()),
  175|             }
  176| 
  177|         if not per_instrument:
  178|             hard_failures.append("No instruments produced backtest results.")
  179|             return self._reject(config_id, hard_failures=hard_failures)
  180| 
  181|         # ── Aggregate across all instruments ──────────────────────────────────
  182|         all_strategy_metrics: dict[str, list[StrategyMetrics]] = {}
  183|         for inst_metrics in all_metrics.values():
  184|             for sid, m in inst_metrics.items():
  185|                 all_strategy_metrics.setdefault(sid, []).append(m)
  186| 
  187|         # Aggregate per-strategy across instruments
  188|         aggregated: dict[str, dict] = {}
  189|         for sid, metric_list in all_strategy_metrics.items():
  190|             total_trades   = sum(m.trade_count  for m in metric_list)
  191|             total_wins     = sum(m.win_count     for m in metric_list)
  192|             total_losses   = sum(m.loss_count    for m in metric_list)
  193|             total_pnl      = sum(m.total_pnl_inr for m in metric_list)
  194|             gross_profit   = sum(m.gross_profit  for m in metric_list)
  195|             gross_loss     = sum(m.gross_loss     for m in metric_list)
  196|             max_dd         = max(m.max_drawdown   for m in metric_list)
  197|             decided        = total_wins + total_losses
  198|             wr             = (total_wins / decided) if decided > 0 else 0.0
  199|             pf             = (gross_profit / gross_loss) if gross_loss > 0 else 0.0
  200|             aggregated[sid] = {
  201|                 "trades": total_trades, "wins": total_wins, "losses": total_losses,
  202|                 "win_rate": round(wr, 4), "profit_factor": round(pf, 3),
  203|                 "total_pnl_inr": round(total_pnl, 2), "max_drawdown": round(max_dd, 2),
  204|             }
  205| 
  206|         # ── Hard gate 1: min trades per strategy ──────────────────────────────
  207|         low_trade_strategies = [
  208|             sid for sid, agg in aggregated.items()
  209|             if agg["trades"] < self._min_trades
  210|         ]
  211|         if low_trade_strategies:
  212|             hard_failures.append(
  213|                 f"Strategies with < {self._min_trades} trades across all instruments: "
  214|                 f"{low_trade_strategies}"
  215|             )
  216| 
  217|         # ── Hard gate 2: portfolio win rate ───────────────────────────────────
  218|         total_wins_all   = sum(a["wins"]   for a in aggregated.values())
  219|         total_losses_all = sum(a["losses"] for a in aggregated.values())
  220|         decided_all = total_wins_all + total_losses_all
  221|         portfolio_wr = (total_wins_all / decided_all) if decided_all > 0 else 0.0
  222|         if portfolio_wr < self._min_wr:
  223|             hard_failures.append(
  224|                 f"Portfolio win rate {portfolio_wr:.1%} below minimum {self._min_wr:.1%}."
  225|             )
  226| 
  227|         # ── Hard gate 3: max drawdown ─────────────────────────────────────────
  228|         worst_dd = max((a["max_drawdown"] for a in aggregated.values()), default=0.0)
  229|         if worst_dd > self._max_dd:
  230|             hard_failures.append(
  231|                 f"Max drawdown INR {worst_dd:,.0f} exceeds limit INR {self._max_dd:,.0f}."
  232|             )
  233| 
  234|         # ── Soft warnings ─────────────────────────────────────────────────────
  235|         for sid, agg in aggregated.items():
  236|             if agg["win_rate"] < 0.30:
  237|                 warnings.append(f"{sid}: win_rate={agg['win_rate']:.1%} < 30%")
  238|             if agg["profit_factor"] < 1.0 and agg["trades"] >= self._min_trades:
  239|                 warnings.append(f"{sid}: profit_factor={agg['profit_factor']:.2f} < 1.0")
  240| 
  241|         # ── Metrics summary ───────────────────────────────────────────────────
  242|         inst_scores = [pi["score"] for pi in per_instrument.values()]
  243|         mean_score  = round(sum(inst_scores) / len(inst_scores), 4) if inst_scores else 0.0
  244|         total_trades_all = sum(a["trades"] for a in aggregated.values())
  245| 
  246|         metrics_summary = {
  247|             "final_score":         mean_score,
  248|             "mean_score":          mean_score,
  249|             "consistency_penalty": 0.0,
  250|             "total_trades":        total_trades_all,
  251|             "portfolio_win_rate":  round(portfolio_wr, 4),
  252|             "max_drawdown_across": round(worst_dd, 2),
  253|             "aggregated_per_strategy": aggregated,
  254|         }
  255| 
  256|         decision = "APPROVE" if not hard_failures else "REJECT"
  257|         return {
  258|             "decision":           decision,
  259|             "config_id":          config_id,
  260|             "validated_at":       datetime.now(timezone.utc).isoformat(),
  261|             "params":             {"strategy_system": "10-strategy-v2"},
  262|             "metrics":            metrics_summary,
  263|             "per_instrument":     per_instrument,
  264|             "instruments_tested": list(per_instrument.keys()),
  265|             "hard_failures":      hard_failures,
  266|             "warnings":           warnings,
  267|         }

### governance.multi_strategy_validator:MultiStrategyValidator._reject  (src/governance/multi_strategy_validator.py:284-295)
  284|     def _reject(config_id: str, hard_failures: list) -> dict:
  285|         return {
  286|             "decision":           "REJECT",
  287|             "config_id":          config_id,
  288|             "validated_at":       datetime.now(timezone.utc).isoformat(),
  289|             "params":             {},
  290|             "metrics":            {"final_score": 0.0},
  291|             "per_instrument":     {},
  292|             "instruments_tested": [],
  293|             "hard_failures":      hard_failures,
  294|             "warnings":           [],
  295|         }

### governance.strategy_backtest:StrategyBacktester.__init__  (src/governance/strategy_backtest.py:127-137)
  127|     def __init__(
  128|         self,
  129|         pair: str = "EURUSD",
  130|         timeframe: str = "M15",
  131|         warmup: int = _WARMUP,
  132|         max_forward_candles: int = _MAX_FWD,
  133|     ) -> None:
  134|         self._pair     = pair
  135|         self._tf       = timeframe
  136|         self._warmup   = warmup
  137|         self._max_fwd  = max_forward_candles
TRIVIAL (omitted, <= 4 lines): MultiStrategyValidator._instrument_score, MultiStrategyValidator._portfolio_win_rate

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


============================== PACKET B-0061 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0061 (tier B) - root governance.orchestrator:GovernanceOrchestrator.run
- Intended behaviour (spec):
  [governance.orchestrator] (authority: src/governance/orchestrator.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - governance/orchestrator.py ════════════════════════════════════════════════════════════════════════════ GovernanceOrchestrator — full 4-step governance loop.
  - Replaces the pseudocode outline in the deleted exectue_governance_scripts.py.
  - Pipeline ──────── Step 1 ReflectionBuffer.load_and_merge() Joins collector.jsonl (decisions) with trades CSV (outcomes). Step 2 ReflectionBuffer.generate_prompt_payload() Analyses feature divergence between wins/losses → meta_prompt.txt Step 3 MetaGovernorExecutor.run_inference() Runs BitNet LLM on the prompt → raw config patch JSON. MetaGovernorExecutor.extract_and_validate_config() Parses and validates the patch (requires fusion_min_score key). MetaGovernorExecutor.log_governance_event() Appends event to governance_audit.jsonl. Step 4 ShadowPromotionGate.stage_candidate() Writes candidate.js
  - CLI ─── python src/governance/orchestrator.py \ --collector-log logs/collector.jsonl \ --trades-csv results/AUDUSD_trades.csv \ --baseline-pnl 5.23
  - Optional overrides: --active-config configs/production/v1_multi_2026_03.json --bitnet-bin ./bitnet/bin/main --model-path ./models/bitnet_b1_58_70b.gguf --audit-log logs/governance_audit.jsonl --prompt-path logs/meta_prompt.txt
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): GovernanceOrchestrator.run -> ReflectionBuffer.__init__ -> ReflectionBuffer.load_and_merge [i] -> ReflectionBuffer.generate_prompt_payload [i] -> ReflectionBuffer._prompt_from_compressed_summary -> MetaGovernorExecutor.run_inference [i] -> MetaGovernorExecutor.extract_and_validate_config [i] -> MetaGovernorExecutor.log_governance_event [i]
- Called from: agent.modes.governance_mode:_meta_governor_dry_run, agent.modes.governance_mode:_reflection_generate_prompt, agent.modes.governance_mode:_reflection_load_merge

CODE (only these functions are under review; STUBS are context only)
### governance.orchestrator:GovernanceOrchestrator.run  (src/governance/orchestrator.py:92-218)
   92|     def run(
   93|         self,
   94|         collector_log: str | None,
   95|         trades_csv: str | None,
   96|         baseline_pnl: float,
   97|         *,
   98|         compressed_summary_path: str | None = None,
   99|     ) -> dict:
  100|         """
  101|         Execute the full 4-step governance loop.
  102| 
  103|         Either pass `collector_log` + `trades_csv` (legacy raw-log path) OR
  104|         `compressed_summary_path` pointing at JSON produced by
  105|         scripts/analysis/compress_logs_for_llm.py.
  106| 
  107|         Parameters
  108|         ----------
  109|         collector_log : path to Collector JSONL output (decisions). May be None
  110|                         when compressed_summary_path is provided.
  111|         trades_csv    : path to backtest trades CSV (outcomes with pnl_rr_net).
  112|                         May be None when compressed_summary_path is provided.
  113|         baseline_pnl  : PnL of the current active config on the same data,
  114|                         used as the promotion threshold.
  115|         compressed_summary_path : optional pre-computed summary JSON path.
  116| 
  117|         Returns
  118|         -------
  119|         dict with keys:
  120|             patch     : validated config patch from MetaGovernor (or None if
  121|                         reflection failed).
  122|             promoted  : bool — whether the candidate was promoted.
  123|             reason    : human-readable outcome explanation.
  124|         """
  125|         # ── Step 1+2: Reflection ──────────────────────────────────────────────
  126|         compressed_summary = None
  127|         if compressed_summary_path:
  128|             log.info("Step 1/4  Loading compressed summary %s …", compressed_summary_path)
  129|             try:
  130|                 compressed_summary = json.loads(
  131|                     Path(compressed_summary_path).read_text(encoding="utf-8")
  132|                 )
  133|             except Exception as exc:
  134|                 log.error("Failed to load compressed summary: %s", exc)
  135|                 return {"patch": None, "promoted": False, "reason": str(exc)}
  136|             reflection = ReflectionBuffer(
  137|                 compressed_summary=compressed_summary,
  138|             )
  139|         else:
  140|             log.info("Step 1/4  Loading and merging decisions + trade outcomes …")
  141|             reflection = ReflectionBuffer(
  142|                 logs_path=collector_log,
  143|                 trades_path=trades_csv,
  144|             )
  145|         try:
  146|             df = reflection.load_and_merge()
  147|         except Exception as exc:
  148|             log.error("ReflectionBuffer.load_and_merge failed: %s", exc)
  149|             return {"patch": None, "promoted": False, "reason": str(exc)}
  150| 
  151|         log.info("Step 2/4  Generating prompt payload …")
  152|         prompt = reflection.generate_prompt_payload(df, output_path=self.prompt_path)
  153|         if prompt is None:
  154|             reason = (
  155|                 "Insufficient win/loss data for divergence analysis. "
  156|                 "Run more backtests before governance."
  157|             )
  158|             log.warning(reason)
  159|             return {"patch": None, "promoted": False, "reason": reason}
  160| 
  161|         # ── Step 3: MetaGovernor inference ────────────────────────────────────
  162|         log.info("Step 3/4  Running MetaGovernor inference …")
  163|         try:
  164|             raw_output = self.executor.run_inference(prompt_path=self.prompt_path)
  165|             patch = self.executor.extract_and_validate_config(raw_output)
  166|         except (ValueError, KeyError) as exc:
  167|             log.error("MetaGovernor output invalid: %s", exc)
  168|             self.executor.log_governance_event(
  169|                 event_type="INFERENCE_FAILED",
  170|                 engine_id="meta_governor",
  171|                 metrics_snapshot={"error": str(exc)},
  172|                 decision={"action": "abort"},
  173|             )
  174|             return {"patch": None, "promoted": False, "reason": str(exc)}
  175| 
  176|         log.info("Patch extracted: %s", json.dumps(patch))
  177|         self.executor.log_governance_event(
  178|             event_type="PATCH_EXTRACTED",
  179|             engine_id="meta_governor",
  180|             metrics_snapshot={"baseline_pnl": baseline_pnl},
  181|             decision=patch,
  182|         )
  183| 
  184|         # ── Step 4: Shadow promotion ──────────────────────────────────────────
  185|         log.info("Step 4/4  Staging candidate and running shadow backtest …")
  186|         self.shadow_gate.stage_candidate(patch)
  187| 
  188|         try:
  189|             shadow_pnl, n_trades = self.shadow_gate.execute_shadow_test()
  190|         except Exception as exc:
  191|             log.error("Shadow backtest failed: %s", exc)
  192|             self.executor.log_governance_event(
  193|                 event_type="SHADOW_BACKTEST_FAILED",
  194|                 engine_id="shadow_gate",
  195|                 metrics_snapshot={"error": str(exc)},
  196|                 decision={"action": "abort"},
  197|             )
  198|             return {"patch": patch, "promoted": False, "reason": str(exc)}
  199| 
  200|         result = self.shadow_gate.promote_if_superior(
  201|             baseline_pnl=baseline_pnl,
  202|             shadow_pnl=shadow_pnl,
  203|             n_shadow_trades=n_trades,
  204|         )
  205| 
  206|         self.executor.log_governance_event(
  207|             event_type="PROMOTION_DECISION",
  208|             engine_id="shadow_gate",
  209|             metrics_snapshot={
  210|                 "baseline_pnl": baseline_pnl,
  211|                 "shadow_pnl": shadow_pnl,
  212|                 "n_trades": n_trades,
  213|             },
  214|             decision=result,
  215|         )
  216| 
  217|         log.info("Governance complete. promoted=%s  reason=%s", result["promoted"], result["reason"])
  218|         return {"patch": patch, "promoted": result["promoted"], "reason": result["reason"]}

### governance.reflection_buffer_advanced:ReflectionBuffer.__init__  (src/governance/reflection_buffer_advanced.py:7-19)
    7|     def __init__(
    8|         self,
    9|         logs_path="logs/collector.jsonl",
   10|         trades_path="results/real_backtest/AUDUSD_trades.csv",
   11|         *,
   12|         compressed_summary: dict | None = None,
   13|     ):
   14|         self.logs_path = Path(logs_path)
   15|         self.trades_path = Path(trades_path)
   16|         # Optional pre-computed summary produced by
   17|         # scripts/analysis/compress_logs_for_llm.py. When set, the buffer
   18|         # bypasses raw log parsing and builds prompts directly from the dict.
   19|         self.compressed_summary = compressed_summary

### governance.reflection_buffer_advanced:ReflectionBuffer.load_and_merge  (src/governance/reflection_buffer_advanced.py:21-62)
   21|     def load_and_merge(self) -> pd.DataFrame:
   22|         if self.compressed_summary is not None:
   23|             # Compressed-summary path skips the raw merge — return an empty
   24|             # DataFrame so callers that only use generate_prompt_payload()
   25|             # still work, and any column lookups fail loudly.
   26|             return pd.DataFrame()
   27|         decisions = []
   28|         with open(self.logs_path, 'r') as f:
   29|             for line in f:
   30|                 d = json.loads(line)
   31|                 row = {
   32|                     "candle_idx": d.get("candle_idx"),
   33|                     "decision": d.get("decision"),
   34|                     "final_score": d.get("final_score", 0.0),
   35|                     "reason": d.get("reason", "")
   36|                 }
   37|                 row.update(d.get("features", {}))
   38|                 decisions.append(row)
   39| 
   40|         df_decisions = pd.DataFrame(decisions)
   41|         df_trades = pd.read_csv(self.trades_path)
   42|         df_decisions['candle_idx'] = pd.to_numeric(df_decisions['candle_idx'], errors='coerce')
   43|         df_trades['candle_idx'] = pd.to_numeric(df_trades['candle_idx'], errors='coerce')
   44| 
   45|         # Drop rows with missing candle_idx
   46|         df_decisions = df_decisions.dropna(subset=['candle_idx'])
   47|         df_trades = df_trades.dropna(subset=['candle_idx'])
   48| 
   49|         # Convert to int
   50|         df_decisions['candle_idx'] = df_decisions['candle_idx'].astype(int)
   51|         df_trades['candle_idx'] = df_trades['candle_idx'].astype(int)
   52|         # Ensure candle_idx exists in trades
   53|         if 'candle_idx' not in df_trades.columns:
   54|             raise ValueError("trades.csv missing 'candle_idx' column. Did you apply Gap 3 patch?")
   55| 
   56|         df_merged = pd.merge(
   57|             df_decisions,
   58|             df_trades[['candle_idx', 'pnl_rr_net', 'exit_reason']],  # use pnl_rr_net
   59|             on='candle_idx',
   60|             how='left'
   61|         )
   62|         return df_merged

### governance.reflection_buffer_advanced:ReflectionBuffer.generate_prompt_payload  (src/governance/reflection_buffer_advanced.py:64-110)
   64|     def generate_prompt_payload(self, df: pd.DataFrame, output_path="logs/meta_prompt.txt"):
   65|         if self.compressed_summary is not None:
   66|             return self._prompt_from_compressed_summary(output_path)
   67| 
   68|         # Filter only ACCEPT decisions (since REJECT has no outcome)
   69|         df_accepts = df[df['decision'] == 'ACCEPT'].dropna(subset=['pnl_rr_net'])
   70|         
   71|         true_accepts = df_accepts[df_accepts['pnl_rr_net'] > 0]
   72|         false_accepts = df_accepts[df_accepts['pnl_rr_net'] <= 0]
   73| 
   74|         if len(true_accepts) == 0 or len(false_accepts) == 0:
   75|             print("Insufficient data for divergence analysis. Need both wins and losses.")
   76|             return None
   77| 
   78|         ta_means = true_accepts[CANONICAL_FEATURES].mean()
   79|         fa_means = false_accepts[CANONICAL_FEATURES].mean()
   80| 
   81|         divergence = (fa_means - ta_means).abs().sort_values(ascending=False)
   82|         top_features = divergence.head(3).index.tolist()
   83|         top_diffs = [f"{fa_means[f]-ta_means[f]:+.3f}" for f in top_features]
   84| 
   85|         prompt = f"""[SYSTEM] You are the Nexus Meta-Governor. Your role is strict, deterministic parameter optimization. Do not explain your reasoning. Output ONLY a valid JSON object.
   86| 
   87| [CURRENT STATE]
   88| Total True Accepts (wins): {len(true_accepts)}
   89| Total False Accepts (losses): {len(false_accepts)}
   90| 
   91| [FEATURE DIVERGENCE]
   92| The following features show the highest deviation during losing trades:
   93| 1. {top_features[0]}: {top_diffs[0]} (losses - wins)
   94| 2. {top_features[1]}: {top_diffs[1]}
   95| 3. {top_features[2]}: {top_diffs[2]}
   96| 
   97| [TASK]
   98| Based on this divergence, output a JSON patch to adjust `fusion_min_score` and `weak_component_threshold` to filter out these losing setups.
   99| 
  100| [REQUIRED OUTPUT FORMAT]
  101| {{
  102|     "decision_engine": {{
  103|         "weak_component_threshold": <float>
  104|     }},
  105|     "fusion_min_score": <float>
  106| }}"""
  107|         with open(output_path, 'w') as f:
  108|             f.write(prompt)
  109|         print(f"Reflection payload written to {output_path}")
  110|         return prompt

### governance.reflection_buffer_advanced:ReflectionBuffer._prompt_from_compressed_summary  (src/governance/reflection_buffer_advanced.py:112-158)
  112|     def _prompt_from_compressed_summary(self, output_path: str) -> str:
  113|         """Build a meta-governor prompt directly from a compressed summary dict.
  114| 
  115|         Schema mirrors what scripts/analysis/compress_logs_for_llm.py emits:
  116|           {summary, data, anomalies}
  117|         Avoids re-parsing the raw collector log / trades CSV.
  118|         """
  119|         s = self.compressed_summary or {}
  120|         summary = s.get("summary", {})
  121|         data = s.get("data", {})
  122|         anomalies = s.get("anomalies", [])
  123|         n_total = summary.get("n_total", 0)
  124|         counts_outcome = summary.get("counts_outcome", {})
  125|         top_pos = data.get("top_positive_corr", [])[:3]
  126|         top_neg = data.get("top_negative_corr", [])[:3]
  127|         delta = data.get("top_tp_minus_sl_delta", [])[:3]
  128|         anomaly_count = len(anomalies)
  129| 
  130|         def _fmt_pairs(pairs):
  131|             return ", ".join(f"{name}={val:+.3f}" for name, val in pairs) or "n/a"
  132| 
  133|         prompt = (
  134|             "[SYSTEM] You are the Nexus Meta-Governor. Your role is strict, "
  135|             "deterministic parameter optimization. Do not explain your reasoning. "
  136|             "Output ONLY a valid JSON object.\n\n"
  137|             "[COMPRESSED SUMMARY]\n"
  138|             f"records={n_total} | outcomes={counts_outcome} | "
  139|             f"rr_mean={summary.get('rr_mean')} rr_std={summary.get('rr_std')}\n\n"
  140|             "[TOP FEATURE CORRELATIONS WITH RR]\n"
  141|             f"positive: {_fmt_pairs(top_pos)}\n"
  142|             f"negative: {_fmt_pairs(top_neg)}\n"
  143|             f"tp_minus_sl_delta: {_fmt_pairs(delta)}\n"
  144|             f"anomalies_flagged: {anomaly_count}\n\n"
  145|             "[TASK]\n"
  146|             "Output a JSON patch adjusting `fusion_min_score` and "
  147|             "`weak_component_threshold` so weak setups are filtered.\n\n"
  148|             "[REQUIRED OUTPUT FORMAT]\n"
  149|             "{\n"
  150|             "    \"decision_engine\": {\"weak_component_threshold\": <float>},\n"
  151|             "    \"fusion_min_score\": <float>\n"
  152|             "}"
  153|         )
  154|         Path(output_path).parent.mkdir(parents=True, exist_ok=True)
  155|         with open(output_path, "w", encoding="utf-8") as fh:
  156|             fh.write(prompt)
  157|         print(f"Reflection payload (compressed) written to {output_path}")
  158|         return prompt

### governance.bitnet_governance_executor:MetaGovernorExecutor.run_inference  (src/governance/bitnet_governance_executor.py:18-32)
   18|     def run_inference(self, prompt_path="logs/meta_prompt.txt") -> str:
   19|         with open(prompt_path, 'r') as f:
   20|             prompt = f.read()
   21| 
   22|         cmd = [
   23|             self.bitnet_bin,
   24|             "-m", self.model_path,
   25|             "-p", prompt,
   26|             "-n", "256",
   27|             "--temp", "0.1",
   28|             "-c", "2048"
   29|         ]
   30| 
   31|         result = subprocess.run(cmd, capture_output=True, text=True)
   32|         return result.stdout

### governance.bitnet_governance_executor:MetaGovernorExecutor.extract_and_validate_config  (src/governance/bitnet_governance_executor.py:34-46)
   34|     def extract_and_validate_config(self, raw_output: str) -> dict:
   35|         match = re.search(r'\{.*\}', raw_output, re.DOTALL)
   36| 
   37|         if not match:
   38|             raise ValueError("No JSON found.")
   39| 
   40|         json_str = match.group(0)
   41|         candidate_config = json.loads(json_str)
   42| 
   43|         if "fusion_min_score" not in candidate_config:
   44|             raise KeyError("Missing keys")
   45| 
   46|         return candidate_config

### governance.bitnet_governance_executor:MetaGovernorExecutor.log_governance_event  (src/governance/bitnet_governance_executor.py:48-96)
   48|     def log_governance_event(
   49|         self,
   50|         event_type: str,
   51|         engine_id: str,
   52|         metrics_snapshot,
   53|         decision,
   54|         audit_log_path: str = None,
   55|     ) -> dict:
   56|         if not event_type:
   57|             raise ValueError("event_type is required")
   58|         if not engine_id:
   59|             raise ValueError("engine_id is required")
   60| 
   61|         if isinstance(metrics_snapshot, dict):
   62|             normalized_metrics = metrics_snapshot
   63|         elif metrics_snapshot is None:
   64|             normalized_metrics = {}
   65|         else:
   66|             normalized_metrics = {"value": metrics_snapshot}
   67| 
   68|         if isinstance(decision, dict):
   69|             normalized_decision = decision
   70|         else:
   71|             normalized_decision = {"summary": str(decision)}
   72| 
   73|         event = {
   74|             "timestamp": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
   75|             "event_type": event_type,
   76|             "engine_id": engine_id,
   77|             "metrics_snapshot": normalized_metrics,
   78|             "decision": normalized_decision,
   79|         }
   80| 
   81|         path = audit_log_path or self.audit_log_path
   82|         directory = os.path.dirname(path)
   83|         if directory:
   84|             os.makedirs(directory, exist_ok=True)
   85| 
   86|         print(f"📝 Writing governance event to: {os.path.abspath(path)}")
   87|         
   88|         with open(path, "a", encoding="utf-8") as f:
   89|             line = json.dumps(event, sort_keys=True) + "\n"
   90|             f.write(line)
   91|             f.flush()
   92|             os.fsync(f.fileno())
   93|         
   94|         print(f"✅ Event written OK: {event['event_type']} / {event['engine_id']}")
   95| 
   96|         return event
STUBS (callees outside this flow - signature + first docstring line only)
- governance.shadow_promotion_gate:ShadowPromotionGate.stage_candidate  src/governance/shadow_promotion_gate.py:135  `def stage_candidate(self, candidate_patch: dict) -> None:`  - Write the candidate config to disk for the shadow backtest.
- governance.shadow_promotion_gate:ShadowPromotionGate.execute_shadow_test  src/governance/shadow_promotion_gate.py:152  `def execute_shadow_test(self) -> tuple[float, int]:`  - Run the shadow backtest and return (total_pnl, n_trades).
- governance.shadow_promotion_gate:ShadowPromotionGate.promote_if_superior  src/governance/shadow_promotion_gate.py:187  `def promote_if_superior(`  - Promote the candidate config if it passes both gates:

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.search[4]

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

