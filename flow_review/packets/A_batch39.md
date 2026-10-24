
============================== PACKET A-0030 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0030 (tier A) - root config_layer.crt_setup_context:install_setup_delegation
- Intended behaviour (spec):
  [config_layer] (authority: CLAUDE.md 4.0, 6.5)
  - ACTIVE_VERSION is the only runtime truth; a missing/unknown key must fail fast (RuntimeError / ValueError), never silently default.
  - Config reads use strict _require-style accessors; soft `.get(key, literal)` for new behavioural knobs is deprecated.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): install_setup_delegation
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### config_layer.crt_setup_context:install_setup_delegation  (src/config_layer/crt_setup_context.py:60-86)
   60| def install_setup_delegation(cls: type) -> type:
   61|     """Give ``cls`` (a dataclass with a ``setup: SetupContext`` field) the setup fields as
   62|     properties that read and write ``self.setup``, and an ``__init__`` that still accepts them
   63|     as keyword arguments (``EngineState(active_range=..., direction=...)``)."""
   64|     for name in SETUP_FIELDS:
   65|         if name in getattr(cls, "__dataclass_fields__", {}):
   66|             raise TypeError(f"{cls.__name__}.{name} is both a field and a setup field")
   67| 
   68|         def _get(self, _n=name):
   69|             return getattr(self.setup, _n)
   70| 
   71|         def _set(self, value, _n=name):
   72|             setattr(self.setup, _n, value)
   73| 
   74|         setattr(cls, name, property(_get, _set, doc=f"SetupContext.{name}"))
   75| 
   76|     generated_init = cls.__init__
   77| 
   78|     def __init__(self, *args, **kwargs):
   79|         setup_kwargs = {k: kwargs.pop(k) for k in list(kwargs) if k in SETUP_FIELDS}
   80|         generated_init(self, *args, **kwargs)
   81|         for k, v in setup_kwargs.items():
   82|             setattr(self.setup, k, v)
   83| 
   84|     __init__.__doc__ = generated_init.__doc__
   85|     cls.__init__ = __init__
   86|     return cls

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


============================== PACKET A-0031 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0031 (tier A) - root config_layer.crt_sweep_taxonomy:wick_bonus
- Intended behaviour (spec):
  [config_layer] (authority: CLAUDE.md 4.0, 6.5)
  - ACTIVE_VERSION is the only runtime truth; a missing/unknown key must fail fast (RuntimeError / ValueError), never silently default.
  - Config reads use strict _require-style accessors; soft `.get(key, literal)` for new behavioural knobs is deprecated.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): wick_bonus -> candle_geometry [i]
- Called from: tools.btcusdt_crt_v3_replay:compute_internals, tools.btcusdt_crt_v3_replay:detect_phase, tools.btcusdt_crt_v3_replay:score_heads

CODE (only these functions are under review; STUBS are context only)
### config_layer.crt_sweep_taxonomy:wick_bonus  (src/config_layer/crt_sweep_taxonomy.py:88-107)
   88| def wick_bonus(
   89|     sweep_type: Optional[str],
   90|     upper_wick: float,
   91|     lower_wick: float,
   92| ) -> float:
   93|     """
   94|     Compute the wick_bonus scalar used by the doc's 4-head scoring (§7.2).
   95| 
   96|     Bonus formula (§7.2 / Table 9):
   97|         TYPE-A PINBAR BEAR    → lower_wick * 0.35
   98|         TYPE-B SHOOTING STAR  → upper_wick * 0.35
   99|         TYPE-C HAMMER         → lower_wick * 0.35
  100|         TYPE-D PINBAR BULL    → upper_wick * 0.35
  101|         None                  → 0.0
  102|     """
  103|     if sweep_type in ("TYPE-A", "TYPE-C"):
  104|         return lower_wick * WICK_BONUS_FACTOR
  105|     if sweep_type in ("TYPE-B", "TYPE-D"):
  106|         return upper_wick * WICK_BONUS_FACTOR
  107|     return 0.0

### config_layer.crt_sweep_taxonomy:candle_geometry  (src/config_layer/crt_sweep_taxonomy.py:110-137)
  110| def candle_geometry(
  111|     open_: float,
  112|     high: float,
  113|     low: float,
  114|     close: float,
  115| ) -> dict:
  116|     """
  117|     Compute the per-candle geometry used by the taxonomy and the doc's scoring.
  118|     Matches Table 3 of the handover doc exactly.
  119| 
  120|     Returns dict with keys: full_range, body, body_ratio, upper_wick, lower_wick, bearish
  121|     """
  122|     full_range = max(high - low, 0.001)  # floor per Table 3
  123|     body = abs(close - open_)
  124|     # T-15 / GD-008/009 (2026-07-20): diagnostic fractions of full_range — NOT
  125|     # FM-003/004 raw wicks and NOT FM-011/012 registered ratio names (those would
  126|     # re-trip the ownership lint). Return-dict KEYS keep historical handover-doc
  127|     # names for tools/btcusdt_crt_v3_replay.py API stability.
  128|     sweep_uw_frac = (high - max(open_, close)) / full_range
  129|     sweep_lw_frac = (min(open_, close) - low) / full_range
  130|     return {
  131|         "full_range": full_range,
  132|         "body":       body,
  133|         "body_ratio": body / full_range,
  134|         "upper_wick": sweep_uw_frac,
  135|         "lower_wick": sweep_lw_frac,
  136|         "bearish":    close < open_,
  137|     }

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


============================== PACKET A-0035 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0035 (tier A) - root config_layer.config_validator:ConfigValidator.validate_production
- Intended behaviour (spec):
  [config_layer] (authority: CLAUDE.md 4.0, 6.5)
  - ACTIVE_VERSION is the only runtime truth; a missing/unknown key must fail fast (RuntimeError / ValueError), never silently default.
  - Config reads use strict _require-style accessors; soft `.get(key, literal)` for new behavioural knobs is deprecated.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): load_goal_spec -> GoalSpec.disabled -> GoalSpec.from_prod_config -> _require -> _bound
- Called from: config_layer.config_validator:_run_quality_gates, config_layer.goal_validator:GoalValidator.evaluate, research.goal_alignment:attach_goal_reports, research.goal_alignment:goal_report_for_edge, scripts.research.run_h_g001_001_sweep_veto:run

CODE (only these functions are under review; STUBS are context only)
### config_layer.goal_schema:load_goal_spec  (src/config_layer/goal_schema.py:139-155)
  139| def load_goal_spec(version: Optional[str] = None) -> GoalSpec:
  140|     """Load the active `goal` spec. FAIL-SOFT: a missing section returns a
  141|     disabled spec (advisory off) so lagging configs keep loading (F-018). A
  142|     present-but-malformed section still fails-fast inside `from_prod_config`."""
  143|     try:
  144|         from config_layer.production_config import get_prod_section
  145|         section = get_prod_section("goal", version=version)
  146|     except RuntimeError:
  147|         # Section (or registry) absent — advisory off, never block.
  148|         logger.info("No 'goal' section in active config — Goal Layer advisory disabled.")
  149|         return GoalSpec.disabled()
  150|     except ImportError as exc:
  151|         logger.warning("Could not import production_config for goal load: %s", exc)
  152|         return GoalSpec.disabled()
  153|     if not section:
  154|         return GoalSpec.disabled()
  155|     return GoalSpec.from_prod_config(section)

### config_layer.goal_schema:GoalSpec.from_prod_config  (src/config_layer/goal_schema.py:108-136)
  108|     def from_prod_config(cls, cfg: dict) -> "GoalSpec":
  109|         """Build a GoalSpec from a PRESENT `goal` section dict. Fails-fast (via
  110|         `_require`) on a malformed section. `goal_id` + `enforce` are mandatory;
  111|         `timeframe`/`constraints`/`instruments` are mandatory; every numeric target is optional
  112|         (declare only the bounds you want to track)."""
  113|         # EPIC-84: timeframe / constraints / instruments are REQUIRED keys of a present `goal`
  114|         # section (declare `{}` / `[]` to mean "none"); an absent key is not the same as an empty one.
  115|         tf = _require(cfg, "timeframe")
  116|         cons = _require(cfg, "constraints")
  117|         instruments = tuple(str(s) for s in _require(cfg, "instruments"))
  118|         return cls(
  119|             enabled               = True,
  120|             goal_id               = str(_require(cfg, "goal_id")),
  121|             enforce               = bool(_require(cfg, "enforce")),
  122|             trades_per_month_min    = _bound(cfg, "trades_per_month", "min"),
  123|             trades_per_month_max    = _bound(cfg, "trades_per_month", "max"),
  124|             trades_per_month_target = _bound(cfg, "trades_per_month", "target"),
  125|             avg_rr_min            = _bound(cfg, "avg_rr", "min"),
  126|             win_rate_min          = _bound(cfg, "win_rate", "min"),
  127|             max_drawdown_pct_max  = _bound(cfg, "max_drawdown_pct", "max"),
  128|             risk_per_trade_target = _bound(cfg, "risk_per_trade", "target"),
  129|             expectancy_r_min      = _bound(cfg, "expectancy_r", "min"),
  130|             timeframe_execution   = tf.get("execution"),
  131|             timeframe_structure   = tf.get("structure"),
  132|             instruments           = instruments,
  133|             reaction_only         = cons.get("reaction_only"),
  134|             human_execution       = cons.get("human_execution"),
  135|             no_prediction         = cons.get("no_prediction"),
  136|         )

### config_layer.goal_schema:_require  (src/config_layer/goal_schema.py:45-57)
   45| def _require(cfg: dict, key: str) -> object:
   46|     """Strict accessor — raises if `key` is missing from a PRESENT goal section.
   47| 
   48|     Mirrors `_validator_require` in config_validator.py. Only called once the
   49|     section is known to exist, so a KeyError here means a real misconfiguration
   50|     (not the lagging-config fail-soft path, which is handled in `load_goal_spec`).
   51|     """
   52|     if key not in cfg:
   53|         raise KeyError(
   54|             f"Required config key '{key}' missing from the 'goal' section. "
   55|             f"Add it to the active production config JSON."
   56|         )
   57|     return cfg[key]

### config_layer.goal_schema:_bound  (src/config_layer/goal_schema.py:60-75)
   60| def _bound(cfg: dict, key: str, sub: str) -> Optional[float]:
   61|     """Read a nested range bound, e.g. goal['avg_rr']['min'].
   62| 
   63|     Returns None when the whole range key is absent (a partially-specified goal is
   64|     allowed) OR when this particular sub-bound is not declared (e.g. an optional
   65|     'target' on a min/max range). Fails-fast only when the range key is present but
   66|     MALFORMED — not a dict, or an empty dict declaring no bounds at all."""
   67|     if key not in cfg:
   68|         return None
   69|     block = cfg[key]
   70|     if not isinstance(block, dict) or not block:
   71|         raise KeyError(
   72|             f"goal['{key}'] is present but malformed (expected a non-empty object "
   73|             f"of bounds, e.g. \"{key}\": {{\"{sub}\": <number>}})."
   74|         )
   75|     return float(block[sub]) if sub in block else None
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.production_config:get_prod_section  src/config_layer/production_config.py:490  `def get_prod_section(section: str, version: Optional[str] = None) -> dict:`  - Return a raw dict section from the production config JSON.
TRIVIAL (omitted, <= 4 lines): GoalSpec.disabled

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


============================== PACKET A-0036 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0036 (tier A) - root config_layer.goal_validator:GoalReport.failed_criteria
- Intended behaviour (spec):
  [config_layer] (authority: CLAUDE.md 4.0, 6.5)
  - ACTIVE_VERSION is the only runtime truth; a missing/unknown key must fail fast (RuntimeError / ValueError), never silently default.
  - Config reads use strict _require-style accessors; soft `.get(key, literal)` for new behavioural knobs is deprecated.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): GoalReport.failed_criteria -> GoalReport.to_dict [i] -> GoalValidator.evaluate [i] -> _row
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### config_layer.goal_validator:GoalReport.to_dict  (src/config_layer/goal_validator.py:71-78)
   71|     def to_dict(self) -> Dict[str, Any]:
   72|         return {
   73|             "enabled":  self.enabled,
   74|             "enforced": self.enforced,
   75|             "goal_id":  self.goal_id,
   76|             "decision": self.decision,
   77|             "criteria": list(self.criteria),
   78|         }

### config_layer.goal_validator:GoalValidator.evaluate  (src/config_layer/goal_validator.py:106-138)
  106|     def evaluate(metrics: Mapping[str, float],
  107|                  spec: Optional[GoalSpec] = None) -> GoalReport:
  108|         """Compare `metrics` against `spec` (defaults to the active goal). Pure;
  109|         no I/O beyond the optional one-time spec load.
  110| 
  111|         `metrics` keys understood: trades_per_month, avg_rr, win_rate,
  112|         max_drawdown_pct, expectancy_r. Missing keys ⇒ SKIP (not FAIL).
  113|         """
  114|         if spec is None:
  115|             spec = load_goal_spec()
  116| 
  117|         if not spec.enabled:
  118|             return GoalReport(enabled=False, enforced=False, goal_id=spec.goal_id,
  119|                               decision="PASS", criteria=[])
  120| 
  121|         def g(key: str) -> Optional[float]:
  122|             v = metrics.get(key)
  123|             return None if v is None else float(v)
  124| 
  125|         rows: List[Optional[dict]] = [
  126|             _row("trades_per_month_min", ">=", spec.trades_per_month_min, g(_METRIC_TRADES_PER_MONTH)),
  127|             _row("trades_per_month_max", "<=", spec.trades_per_month_max, g(_METRIC_TRADES_PER_MONTH)),
  128|             _row("avg_rr_min",           ">=", spec.avg_rr_min,           g(_METRIC_AVG_RR)),
  129|             _row("win_rate_min",         ">=", spec.win_rate_min,         g(_METRIC_WIN_RATE)),
  130|             _row("max_drawdown_pct_max", "<=", spec.max_drawdown_pct_max, g(_METRIC_MAX_DD_PCT)),
  131|             _row("expectancy_r_min",     ">=", spec.expectancy_r_min,     g(_METRIC_EXPECTANCY_R)),
  132|         ]
  133|         criteria = [r for r in rows if r is not None]
  134|         decision = "FAIL" if any(c["status"] == "FAIL" for c in criteria) else "PASS"
  135|         return GoalReport(
  136|             enabled=True, enforced=bool(spec.enforce), goal_id=spec.goal_id,
  137|             decision=decision, criteria=criteria,
  138|         )

### config_layer.goal_validator:_row  (src/config_layer/goal_validator.py:81-99)
   81| def _row(name: str, comparator: str, target: Optional[float],
   82|          actual: Optional[float]) -> Optional[dict]:
   83|     """Build one criterion row. Returns None when the goal does not declare this
   84|     bound (so it is not even reported). SKIP when the bound is declared but the
   85|     metric was not supplied. comparator ∈ {">=", "<="}."""
   86|     if target is None:
   87|         return None
   88|     if actual is None:
   89|         return {"name": name, "comparator": comparator, "target": target,
   90|                 "actual": None, "gap": None, "status": "SKIP"}
   91|     if comparator == ">=":
   92|         passed = actual >= target
   93|         gap = round(actual - target, 6)     # positive ⇒ satisfied with margin
   94|     else:  # "<="
   95|         passed = actual <= target
   96|         gap = round(target - actual, 6)     # positive ⇒ satisfied with margin
   97|     return {"name": name, "comparator": comparator, "target": target,
   98|             "actual": round(actual, 6), "gap": gap,
   99|             "status": "PASS" if passed else "FAIL"}
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.goal_schema:load_goal_spec  src/config_layer/goal_schema.py:139  `def load_goal_spec(version: Optional[str] = None) -> GoalSpec:`  - Load the active `goal` spec. FAIL-SOFT: a missing section returns a
TRIVIAL (omitted, <= 4 lines): GoalReport.failed_criteria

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


============================== PACKET A-0037 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0037 (tier A) - root config_layer.htf_state:HTFStateThresholds.__post_init__
- Intended behaviour (spec):
  [config_layer] (authority: CLAUDE.md 4.0, 6.5)
  - ACTIVE_VERSION is the only runtime truth; a missing/unknown key must fail fast (RuntimeError / ValueError), never silently default.
  - Config reads use strict _require-style accessors; soft `.get(key, literal)` for new behavioural knobs is deprecated.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): HTFStateThresholds.__post_init__
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-078: HTFState + ObjectiveStatus exist as a second parent-CRT dimension; objective activation gate is OFF

CODE (only these functions are under review; STUBS are context only)
### config_layer.htf_state:HTFStateThresholds.__post_init__  (src/config_layer/htf_state.py:67-77)
   67|     def __post_init__(self) -> None:
   68|         if self.expansion_min_range_ratio <= 0:
   69|             raise ValueError("expansion_min_range_ratio must be > 0")
   70|         if self.accumulation_max_range_ratio <= 0:
   71|             raise ValueError("accumulation_max_range_ratio must be > 0")
   72|         if self.distribution_min_range_ratio <= 0:
   73|             raise ValueError("distribution_min_range_ratio must be > 0")
   74|         if self.accumulation_max_range_ratio > self.distribution_min_range_ratio:
   75|             raise ValueError(
   76|                 "accumulation_max_range_ratio must be <= distribution_min_range_ratio"
   77|             )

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


============================== PACKET A-0038 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0038 (tier A) - root config_layer.insight_reporter:InsightReporter.session_summary
- Intended behaviour (spec):
  [config_layer] (authority: CLAUDE.md 4.0, 6.5)
  - ACTIVE_VERSION is the only runtime truth; a missing/unknown key must fail fast (RuntimeError / ValueError), never silently default.
  - Config reads use strict _require-style accessors; soft `.get(key, literal)` for new behavioural knobs is deprecated.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): InsightReporter.session_summary -> _pct -> InsightReporter.eval_report [i] -> InsightReporter.regime_alert [i] -> InsightReporter.save [i] -> InsightReporter.clear [i] -> get_reporter [i] -> InsightReporter.__init__
- Called from: training.evaluator:EvalResult.print, training.evaluator:GaussianEvalResult.print

CODE (only these functions are under review; STUBS are context only)
### config_layer.insight_reporter:InsightReporter.session_summary  (src/config_layer/insight_reporter.py:150-199)
  150|     def session_summary(
  151|         self,
  152|         session_name: str,
  153|         trades: Optional[List[Dict]] = None,
  154|         metrics: Optional[Dict[str, Any]] = None,
  155|     ) -> str:
  156|         """
  157|         Narrate a session summary.
  158| 
  159|         Parameters
  160|         ----------
  161|         session_name : e.g. "LONDON", "NEW_YORK", "ASIA"
  162|         trades       : list of trade result dicts (optional — used to compute
  163|                        win_rate / net_rr if not in metrics)
  164|         metrics      : pre-computed session metrics dict (optional)
  165| 
  166|         Returns
  167|         -------
  168|         str — narrative string
  169|         """
  170|         m = metrics or {}
  171| 
  172|         # Derive from trades if not provided
  173|         if trades and not m:
  174|             approved = [t for t in trades if t.get("decision") == "EXECUTE"]
  175|             wins     = [t for t in approved if _pct(t.get("pnl_rr_net", 0)) >= 1.0]
  176|             m = {
  177|                 "n_trades":        len(trades),
  178|                 "approved_trades": len(approved),
  179|                 "win_rate":        len(wins) / len(approved) if approved else 0.0,
  180|                 "net_rr":          sum(_pct(t.get("pnl_rr_net", 0)) for t in approved),
  181|                 "avg_gaussian":    sum(_pct(t.get("ema_momentum_kernel", 0)) for t in approved) / max(len(approved), 1),
  182|                 "avg_ml_rr":       sum(_pct(t.get("expected_rr", 0)) for t in approved) / max(len(approved), 1),
  183|                 "max_drawdown":    0.0,
  184|             }
  185| 
  186|         context = {
  187|             "symbol":           self.symbol,
  188|             "session":          session_name,
  189|             "n_trades":         _safe_fmt(m.get("n_trades")),
  190|             "approved_trades":  _safe_fmt(m.get("approved_trades")),
  191|             "win_rate":         _safe_fmt(m.get("win_rate")),
  192|             "net_rr":           _safe_fmt(m.get("net_rr")),
  193|             "avg_gaussian":     _safe_fmt(m.get("avg_gaussian")),
  194|             "avg_ml_rr":        _safe_fmt(m.get("avg_ml_rr")),
  195|             "max_drawdown":     _safe_fmt(m.get("max_drawdown")),
  196|         }
  197|         narrative = self._generate("session_summary", context)
  198|         self._record("SESSION", narrative)
  199|         return narrative

### config_layer.insight_reporter:_pct  (src/config_layer/insight_reporter.py:70-75)
   70| def _pct(value: Any) -> float:
   71|     """Coerce to float for percentage display."""
   72|     try:
   73|         return float(value)
   74|     except (TypeError, ValueError):
   75|         return 0.0

### config_layer.insight_reporter:InsightReporter.eval_report  (src/config_layer/insight_reporter.py:201-235)
  201|     def eval_report(
  202|         self,
  203|         eval_result: Any,
  204|         model_type: str = "Model",
  205|     ) -> str:
  206|         """
  207|         Narrate a model evaluation result.
  208| 
  209|         Parameters
  210|         ----------
  211|         eval_result : GaussianEvalResult or EvalResult dataclass from evaluator.py,
  212|                       OR a plain dict with the same keys.
  213|         model_type  : label for the model type ("Gaussian", "ML", "Fusion", etc.)
  214| 
  215|         Returns
  216|         -------
  217|         str — narrative string
  218|         """
  219|         def _get(obj, key, default=0.0):
  220|             if isinstance(obj, dict):
  221|                 return obj.get(key, default)
  222|             return getattr(obj, key, default)
  223| 
  224|         context = {
  225|             "model_type":         model_type,
  226|             "n_samples":          _get(eval_result, "n_samples", 0),
  227|             "corr_expected_rr":   _safe_fmt(_get(eval_result, "corr_expected_rr", 0.0)),
  228|             "calibration_error":  _safe_fmt(_get(eval_result, "calibration_error", 0.0)),
  229|             "mean_expected_rr":   _safe_fmt(_get(eval_result, "mean_expected_rr", 0.0)),
  230|             "mean_actual_rr":     _safe_fmt(_get(eval_result, "mean_actual_rr", 0.0)),
  231|             "class_distribution": str(_get(eval_result, "class_distribution", {})),
  232|         }
  233|         narrative = self._generate("eval_report", context)
  234|         self._record("EVAL", narrative)
  235|         return narrative

### config_layer.insight_reporter:InsightReporter.regime_alert  (src/config_layer/insight_reporter.py:268-298)
  268|     def regime_alert(
  269|         self,
  270|         prev_regime: str,
  271|         curr_regime: str,
  272|         volatility: float,
  273|         session: str,
  274|     ) -> str:
  275|         """
  276|         Narrate a regime change event.
  277| 
  278|         Parameters
  279|         ----------
  280|         prev_regime : previous regime label (e.g. "TRENDING", "RANGING")
  281|         curr_regime : new regime label
  282|         volatility  : current ATR-derived volatility value
  283|         session     : trading session name
  284| 
  285|         Returns
  286|         -------
  287|         str — narrative string
  288|         """
  289|         context = {
  290|             "symbol":      self.symbol,
  291|             "prev_regime": prev_regime,
  292|             "curr_regime": curr_regime,
  293|             "volatility":  _safe_fmt(volatility),
  294|             "session":     session,
  295|         }
  296|         narrative = self._generate("regime_alert", context)
  297|         self._record("REGIME", narrative)
  298|         return narrative

### config_layer.insight_reporter:InsightReporter.save  (src/config_layer/insight_reporter.py:304-337)
  304|     def save(self, filename: Optional[str] = None) -> str:
  305|         """
  306|         Write accumulated report entries to a Markdown file.
  307| 
  308|         Parameters
  309|         ----------
  310|         filename : override output filename (default: auto-generated)
  311| 
  312|         Returns
  313|         -------
  314|         str — path to the saved file
  315|         """
  316|         if not self._entries:
  317|             log.info("InsightReporter.save(): no entries to save")
  318|             return ""
  319| 
  320|         if filename is None:
  321|             ts = datetime.now().strftime("%Y%m%d_%H%M%S")
  322|             filename = os.path.join(self.output_dir, f"{self.symbol}_{ts}_insight.md")
  323| 
  324|         header = (
  325|             f"# Trade Insight Report\n"
  326|             f"**Symbol:** {self.symbol}  \n"
  327|             f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}  \n\n"
  328|             f"---\n\n"
  329|         )
  330| 
  331|         body = "\n\n".join(self._entries)
  332| 
  333|         with open(filename, "w", encoding="utf-8") as f:
  334|             f.write(header + body + "\n")
  335| 
  336|         log.info(f"InsightReporter: report saved → {filename}")
  337|         return filename

### config_layer.insight_reporter:get_reporter  (src/config_layer/insight_reporter.py:372-395)
  372| def get_reporter(
  373|     symbol: str = "UNKNOWN",
  374|     output_dir: str = "reports",
  375|     enabled: bool = True,
  376| ) -> InsightReporter:
  377|     """
  378|     Get or create the module-level default InsightReporter.
  379| 
  380|     Useful for simple single-symbol pipelines where one reporter
  381|     should persist for the entire session.
  382| 
  383|     Usage:
  384|         from insight_reporter import get_reporter
  385|         reporter = get_reporter(symbol="EURUSD")
  386|         reporter.trade_decision(score_result, sub_scores)
  387|     """
  388|     global _default_reporter
  389|     if _default_reporter is None or _default_reporter.symbol != symbol:
  390|         _default_reporter = InsightReporter(
  391|             symbol=symbol,
  392|             output_dir=output_dir,
  393|             enabled=enabled,
  394|         )
  395|     return _default_reporter

### config_layer.insight_reporter:InsightReporter.__init__  (src/config_layer/insight_reporter.py:94-108)
   94|     def __init__(
   95|         self,
   96|         symbol: str = "UNKNOWN",
   97|         output_dir: str = "reports",
   98|         enabled: bool = True,
   99|         verbose: bool = True,
  100|     ) -> None:
  101|         self.symbol     = symbol
  102|         self.output_dir = output_dir
  103|         self.enabled    = enabled
  104|         self.verbose    = verbose
  105| 
  106|         self._entries: List[str] = []  # accumulated report lines
  107| 
  108|         os.makedirs(output_dir, exist_ok=True)
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.insight_reporter:_safe_fmt  src/config_layer/insight_reporter.py:58  `def _safe_fmt(value: Any, fmt: str = "") -> Any:`  - Return formatted value or 'N/A' if None.
- config_layer.insight_reporter:InsightReporter._generate  src/config_layer/insight_reporter.py:347  `def _generate(self, report_type: str, context: dict) -> str:`  - Call LLM or fallback, return narrative string.
- config_layer.insight_reporter:InsightReporter._record  src/config_layer/insight_reporter.py:355  `def _record(self, tag: str, narrative: str) -> None:`  - Log and accumulate a report entry.
TRIVIAL (omitted, <= 4 lines): InsightReporter.clear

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

