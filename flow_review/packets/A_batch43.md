
============================== PACKET A-0063 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0063 (tier A) - root config_layer.setup:Setup.from_prod_config
- Intended behaviour (spec):
  [config_layer] (authority: CLAUDE.md 4.0, 6.5)
  - ACTIVE_VERSION is the only runtime truth; a missing/unknown key must fail fast (RuntimeError / ValueError), never silently default.
  - Config reads use strict _require-style accessors; soft `.get(key, literal)` for new behavioural knobs is deprecated.
  [features] (authority: CLAUDE.md 4 (no lookahead; schema hash is load-bearing), F-029, F-051, F-061, F-107, F-118)
  - Features must be point-in-time (no future bars); centered swings are known non-PIT (F-051).
  - Canonical vector order/length is pinned by the schema hash; a change requires re-baselining.
  - `atr` is close-relative; price-unit ATR is atr*close. Names must match their values (F-107).
  - Pattern/geometry quantities have ONE producer (candle_math / derived_math); local re-derivations are defects (F-046, F-047).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): Setup.from_prod_config -> parse_exchange_session_windows -> _parse_hhmm
- Called from: config_layer.crt_engine_v2:CRTEngine.__init__, research.k23_table.heuristics:compute_heuristics, runtime.backtest_v2:BacktestConfig.from_prod_config, runtime.crt_bar_driver:SessionLabeler.__call__
KNOWN (already recorded - do NOT re-report these):
- F-066: MT5-sourced `session`/`hour_of_day` (FM-052) are derived from broker-server time labeled as UTC — 53.36% of XAUUSD bars carry the wrong sess
- F-110: The CRT entry chain founded every active-config XAUUSD trade on an already-invalidated setup and priced it one bar stale — walked honestly, 

CODE (only these functions are under review; STUBS are context only)
### config_layer.setup:Setup.from_prod_config  (src/config_layer/setup.py:82-178)
   82|     def from_prod_config(cls, version: str) -> "Setup":
   83|         """Build a Setup for `version`.
   84| 
   85|         EPIC-84 (user rule 2026-09-28: no defaults, no fallbacks): the `setup`, `backtest` and
   86|         `crt_engine` sections and every key read here are REQUIRED. A missing section or key
   87|         raises (ConfigKeyMissingError / RuntimeError) at load; a present key is validated.
   88|         """
   89|         from config_layer.production_config import get_prod_section
   90|         from config_layer.strict_config import require
   91| 
   92|         setup_section = get_prod_section("setup", version=version)
   93| 
   94|         def _req(section: dict, name: str, key: str):
   95|             return require(section, key, section_name=name, consumer="Setup.from_prod_config",
   96|                            version=version)
   97| 
   98|         target_policy = _req(setup_section, "setup", "target_policy")
   99|         if target_policy not in TARGET_POLICIES:
  100|             raise ValueError(
  101|                 f"Setup: setup.target_policy={target_policy!r} must be one of {TARGET_POLICIES}"
  102|             )
  103| 
  104|         trade_ttl_candles = _req(setup_section, "setup", "trade_ttl_candles")
  105|         if trade_ttl_candles is not None:
  106|             if (
  107|                 not isinstance(trade_ttl_candles, int)
  108|                 or isinstance(trade_ttl_candles, bool)
  109|                 or trade_ttl_candles < 1
  110|             ):
  111|                 raise ValueError(
  112|                     "Setup: setup.trade_ttl_candles must be an int >= 1 or null (no time-stop), "
  113|                     f"got {trade_ttl_candles!r}"
  114|                 )
  115| 
  116|         decider = _req(setup_section, "setup", "decider")
  117|         if decider not in DECIDERS:
  118|             raise ValueError(f"Setup: setup.decider={decider!r} must be one of {DECIDERS}")
  119| 
  120|         entry_semantics = _req(setup_section, "setup", "entry_semantics")
  121|         if entry_semantics not in ENTRY_SEMANTICS:
  122|             raise ValueError(
  123|                 f"Setup: setup.entry_semantics={entry_semantics!r} must be one of {ENTRY_SEMANTICS}"
  124|             )
  125|         retest_stop_guard = _req(setup_section, "setup", "retest_stop_guard")
  126|         if not isinstance(retest_stop_guard, bool):
  127|             raise ValueError(
  128|                 f"Setup: setup.retest_stop_guard must be a JSON boolean, got {retest_stop_guard!r}"
  129|             )
  130| 
  131|         backtest = get_prod_section("backtest", version=version)
  132|         sl_anchor = _req(backtest, "backtest", "sl_anchor")
  133|         if sl_anchor not in SL_ANCHORS:
  134|             raise ValueError(f"Setup: backtest.sl_anchor={sl_anchor!r} must be one of {SL_ANCHORS}")
  135|         session_window_basis = _req(backtest, "backtest", "session_window_basis")
  136|         if session_window_basis not in SESSION_WINDOW_BASES:
  137|             raise ValueError(
  138|                 f"Setup: backtest.session_window_basis={session_window_basis!r} must be "
  139|                 f"one of {SESSION_WINDOW_BASES}"
  140|             )
  141|         htf_reset_exempt_sweep = _req(backtest, "backtest", "htf_reset_exempt_sweep")
  142|         if not isinstance(htf_reset_exempt_sweep, bool):
  143|             raise ValueError(
  144|                 "Setup: backtest.htf_reset_exempt_sweep must be a JSON boolean, got "
  145|                 f"{htf_reset_exempt_sweep!r}"
  146|             )
  147| 
  148|         crt_engine = get_prod_section("crt_engine", version=version)
  149|         retrace_reset_pct = _req(crt_engine, "crt_engine", "retrace_reset_pct")
  150|         if (
  151|             not isinstance(retrace_reset_pct, (int, float))
  152|             or isinstance(retrace_reset_pct, bool)
  153|             or not (0 < float(retrace_reset_pct) <= 1)
  154|         ):
  155|             raise ValueError(
  156|                 f"Setup: crt_engine.retrace_reset_pct={retrace_reset_pct!r} must be in (0, 1]"
  157|             )
  158| 
  159|         exchange_session_windows = None
  160|         if session_window_basis == "exchange_local":
  161|             from features.broker_clock import parse_exchange_session_windows
  162|             exchange_session_windows = dict(
  163|                 _req(backtest, "backtest", "exchange_session_windows"))
  164|             parse_exchange_session_windows(exchange_session_windows)  # fail at LOAD
  165| 
  166|         return cls(
  167|             version=version,
  168|             sl_anchor=sl_anchor,
  169|             target_policy=target_policy,
  170|             trade_ttl_candles=trade_ttl_candles,
  171|             decider=decider,
  172|             entry_semantics=entry_semantics,
  173|             retest_stop_guard=retest_stop_guard,
  174|             retrace_reset_pct=float(retrace_reset_pct),
  175|             session_window_basis=session_window_basis,
  176|             htf_reset_exempt_sweep=htf_reset_exempt_sweep,
  177|             exchange_session_windows=exchange_session_windows,
  178|         )

### features.broker_clock:parse_exchange_session_windows  (src/features/broker_clock.py:133-159)
  133| def parse_exchange_session_windows(raw: Mapping[str, Mapping[str, str]]) -> dict[str, ExchangeWindow]:
  134|     """Validate + parse `backtest.exchange_session_windows`. Fail-closed: never guesses.
  135| 
  136|     Shape: ``{"LONDON": {"tz": "Europe/London", "open": "08:00", "close": "17:00"}, ...}``.
  137|     Raises ValueError on an empty mapping, a missing key, an unknown tz, a bad HH:MM, or a
  138|     window that wraps midnight in its own zone (open >= close).
  139|     """
  140|     if not isinstance(raw, Mapping) or not raw:
  141|         raise ValueError("exchange_session_windows must be a non-empty mapping.")
  142|     out: dict[str, ExchangeWindow] = {}
  143|     for name, spec in raw.items():
  144|         if not isinstance(spec, Mapping) or not {"tz", "open", "close"} <= set(spec):
  145|             raise ValueError(
  146|                 f"exchange_session_windows[{name!r}] needs keys tz/open/close, got {spec!r}.")
  147|         try:
  148|             tz = ZoneInfo(str(spec["tz"]))
  149|         except (ZoneInfoNotFoundError, ValueError) as exc:
  150|             raise ValueError(
  151|                 f"exchange_session_windows[{name!r}].tz={spec['tz']!r} is not a known time zone."
  152|             ) from exc
  153|         o, c = _parse_hhmm(name, "open", spec["open"]), _parse_hhmm(name, "close", spec["close"])
  154|         if not o < c:
  155|             raise ValueError(
  156|                 f"exchange_session_windows[{name!r}]: open {o} must be < close {c} "
  157|                 "(local-day windows only).")
  158|         out[str(name)] = ExchangeWindow(tz, o, c)
  159|     return out

### features.broker_clock:_parse_hhmm  (src/features/broker_clock.py:123-130)
  123| def _parse_hhmm(name: str, key: str, raw) -> dtime:
  124|     try:
  125|         h, m = str(raw).split(":")
  126|         return dtime(int(h), int(m))
  127|     except (ValueError, TypeError) as exc:
  128|         raise ValueError(
  129|             f"exchange_session_windows[{name!r}].{key}={raw!r} must be 'HH:MM'."
  130|         ) from exc
STUBS (callees outside this flow - signature + first docstring line only)
- config_layer.production_config:get_prod_section  src/config_layer/production_config.py:490  `def get_prod_section(section: str, version: Optional[str] = None) -> dict:`  - Return a raw dict section from the production config JSON.
- config_layer.strict_config:require  src/config_layer/strict_config.py:90  `def require(`  - Return ``section[key]``; raise ``ConfigKeyMissingError`` if the key is absent.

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


============================== PACKET A-0064 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0064 (tier A) - root config_layer.setup:Setup.non_default_keys
- Intended behaviour (spec):
  [config_layer] (authority: CLAUDE.md 4.0, 6.5)
  - ACTIVE_VERSION is the only runtime truth; a missing/unknown key must fail fast (RuntimeError / ValueError), never silently default.
  - Config reads use strict _require-style accessors; soft `.get(key, literal)` for new behavioural knobs is deprecated.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): Setup.non_default_keys
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-110: The CRT entry chain founded every active-config XAUUSD trade on an already-invalidated setup and priced it one bar stale — walked honestly, 

CODE (only these functions are under review; STUBS are context only)
### config_layer.setup:Setup.non_default_keys  (src/config_layer/setup.py:180-191)
  180|     def non_default_keys(self) -> dict:
  181|         """§3.7 stamping: every overlay key whose declared value differs from the v5 baseline.
  182| 
  183|         A run must stamp this in its own summary — an empty dict means the Setup is v5 itself
  184|         (§8 P-1 inertness); a non-empty dict names exactly what makes this run not reproducible
  185|         from v5 alone.
  186|         """
  187|         return {
  188|             key: getattr(self, key)
  189|             for key, baseline in V5_BASELINE.items()
  190|             if getattr(self, key) != baseline
  191|         }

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


============================== PACKET A-0066 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0066 (tier A) - root config_layer.stack_version:_ontology_full_slice
- Intended behaviour (spec):
  [config_layer] (authority: CLAUDE.md 4.0, 6.5)
  - ACTIVE_VERSION is the only runtime truth; a missing/unknown key must fail fast (RuntimeError / ValueError), never silently default.
  - Config reads use strict _require-style accessors; soft `.get(key, literal)` for new behavioural knobs is deprecated.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _ontology_full_slice -> append_epoch_record [i] -> resolve_epoch -> _read_epoch_log
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### config_layer.stack_version:_ontology_full_slice  (src/config_layer/stack_version.py:107-112)
  107| def _ontology_full_slice(ontology: Mapping[str, Any]) -> dict:
  108|     """Every section (behavior + provenance-only), same per-entry filter dropped —
  109|     used only inside provenance_hash via the full-file sha256, not recomputed here.
  110|     Kept for callers that want a structural (not byte) view of the whole document.
  111|     """
  112|     return {k: v for k, v in ontology.items() if k != "spec_schema"}

### config_layer.stack_version:append_epoch_record  (src/config_layer/stack_version.py:333-368)
  333| def append_epoch_record(
  334|     stack: StackVersion,
  335|     *,
  336|     repo_root: Path | None = None,
  337|     log_path: Path | None = None,
  338| ) -> dict:
  339|     """Append one record to the epoch ledger and return it.
  340| 
  341|     Mints `kind: STACK_EPOCH` (new `stack_epoch`, monotonic) when `behavior_hash` is
  342|     unseen; otherwise appends `kind: STACK_PROVENANCE` against the existing epoch.
  343|     Never rewrites an existing line. This is the ONLY function in this module that
  344|     writes to disk — `compute_stack_version` / `resolve_epoch` are pure reads.
  345|     """
  346|     import datetime as _dt
  347| 
  348|     root = (repo_root or _REPO_ROOT).resolve()
  349|     path = log_path or (root / _EPOCH_LOG_RELATIVE)
  350|     epoch, is_new = resolve_epoch(stack, repo_root=root, log_path=path)
  351| 
  352|     record = {
  353|         "timestamp": _dt.datetime.now(_dt.timezone.utc).isoformat(),
  354|         "kind": "STACK_EPOCH" if is_new else "STACK_PROVENANCE",
  355|         "stack_epoch": epoch,
  356|         "behavior_hash": stack.behavior_hash,
  357|         "provenance_hash": stack.provenance_hash,
  358|         "active_version": stack.active_version,
  359|         "executing_families": list(stack.executing_families),
  360|         "divergences": list(stack.divergences),
  361|         "authority": "NONE",
  362|     }
  363| 
  364|     path.parent.mkdir(parents=True, exist_ok=True)
  365|     with path.open("a", encoding="utf-8") as f:
  366|         f.write(json.dumps(record, sort_keys=True) + "\n")
  367| 
  368|     return record

### config_layer.stack_version:resolve_epoch  (src/config_layer/stack_version.py:304-330)
  304| def resolve_epoch(
  305|     stack: StackVersion,
  306|     *,
  307|     repo_root: Path | None = None,
  308|     log_path: Path | None = None,
  309| ) -> tuple[int, bool]:
  310|     """Return (stack_epoch, is_new_behavior) for `stack` against the existing ledger.
  311| 
  312|     Read-only — does not append. `is_new_behavior=True` means no prior ledger line
  313|     carries this `behavior_hash`, i.e. calling `append_epoch_record` next will mint a
  314|     new epoch rather than a provenance-only record against an existing one.
  315|     """
  316|     root = (repo_root or _REPO_ROOT).resolve()
  317|     path = log_path or (root / _EPOCH_LOG_RELATIVE)
  318|     records = _read_epoch_log(path)
  319| 
  320|     seen_behavior_hashes: dict[str, int] = {}
  321|     max_epoch = 0
  322|     for rec in records:
  323|         if rec.get("kind") == "STACK_EPOCH":
  324|             epoch = int(rec["stack_epoch"])
  325|             max_epoch = max(max_epoch, epoch)
  326|             seen_behavior_hashes.setdefault(rec["behavior_hash"], epoch)
  327| 
  328|     if stack.behavior_hash in seen_behavior_hashes:
  329|         return seen_behavior_hashes[stack.behavior_hash], False
  330|     return max_epoch + 1, True

### config_layer.stack_version:_read_epoch_log  (src/config_layer/stack_version.py:291-301)
  291| def _read_epoch_log(path: Path) -> list[dict]:
  292|     if not path.exists():
  293|         return []
  294|     lines: list[dict] = []
  295|     with path.open("r", encoding="utf-8") as f:
  296|         for line in f:
  297|             line = line.strip()
  298|             if not line:
  299|                 continue
  300|             lines.append(json.loads(line))
  301|     return lines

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


============================== PACKET A-0067 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0067 (tier A) - root config_layer.state_contract:StateContract.__post_init__
- Intended behaviour (spec):
  [config_layer] (authority: CLAUDE.md 4.0, 6.5)
  - ACTIVE_VERSION is the only runtime truth; a missing/unknown key must fail fast (RuntimeError / ValueError), never silently default.
  - Config reads use strict _require-style accessors; soft `.get(key, literal)` for new behavioural knobs is deprecated.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): StateContract.__post_init__ -> StateContractBundle.get [i] -> StateContractBundle.state_ids [i]
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### config_layer.state_contract:StateContract.__post_init__  (src/config_layer/state_contract.py:36-42)
   36|     def __post_init__(self) -> None:
   37|         if not self.state_id or not isinstance(self.state_id, str):
   38|             raise ValueError("StateContract.state_id must be a non-empty string")
   39|         if not self.state_id.isidentifier() and not self.state_id.replace("_", "").isalnum():
   40|             # CRT states are SCREAMING_SNAKE; allow underscores + alnum only.
   41|             if not all(c.isalnum() or c == "_" for c in self.state_id):
   42|                 raise ValueError(f"StateContract.state_id invalid: {self.state_id!r}")

### config_layer.state_contract:StateContractBundle.get  (src/config_layer/state_contract.py:60-67)
   60|     def get(self, state_id: str) -> StateContract:
   61|         try:
   62|             return self.contracts[state_id]
   63|         except KeyError as exc:
   64|             raise KeyError(
   65|                 f"No StateContract for state_id={state_id!r}; "
   66|                 f"known={sorted(self.contracts)}"
   67|             ) from exc
TRIVIAL (omitted, <= 4 lines): StateContractBundle.state_ids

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


============================== PACKET A-0071 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0071 (tier A) - root config_layer.state_identity:CRTConfig.__post_init__
- Intended behaviour (spec):
  [config_layer] (authority: CLAUDE.md 4.0, 6.5)
  - ACTIVE_VERSION is the only runtime truth; a missing/unknown key must fail fast (RuntimeError / ValueError), never silently default.
  - Config reads use strict _require-style accessors; soft `.get(key, literal)` for new behavioural knobs is deprecated.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): CRTConfig.__post_init__
- Called from: (none in repo - entry point or dead code)
KNOWN (already recorded - do NOT re-report these):
- F-071: The committed repository was not the running system — 239 of 476 `src/` modules (50.2%), the entire Semantic OS, all CI, and the pre-commit 
- F-075: A real calendar-true HTF parent candle + 3-candle CRT construct (C1/C2/C3) now exists and is wired as a parent-timeframe bias gate, ON by de
- F-077: Romeo/Sujan 4H CRT is not the same object as repo H4 ParentCRT or the M15 episode — equivalence is NOT established

CODE (only these functions are under review; STUBS are context only)
### config_layer.state_identity:CRTConfig.__post_init__  (src/config_layer/state_identity.py:307-358)
  307|     def __post_init__(self) -> None:
  308|         """Fail-closed validation for IC-007 PLAN-001/PLAN-002 HOW keys (and future strict knobs)."""
  309|         # [SEM-021] Fail closed on an unrecognised precedence rather than silently defaulting.
  310|         # A typo that quietly fell back to "after_resting_fills" would produce a run labelled
  311|         # as the other arm — the two are NOT equivalent, and a mislabelled arm is worse than
  312|         # a crash because it looks like evidence.
  313|         _prec = self.displacement_origin_kill_precedence
  314|         if _prec not in _VALID_KILL_PRECEDENCE:
  315|             raise ValueError(
  316|                 f"displacement_origin_kill_precedence must be one of "
  317|                 f"{sorted(_VALID_KILL_PRECEDENCE)}, got {_prec!r}"
  318|             )
  319|         if not isinstance(self.displacement_origin_kill_enabled, bool):
  320|             raise ValueError(
  321|                 "displacement_origin_kill_enabled must be a bool, got "
  322|                 f"{type(self.displacement_origin_kill_enabled).__name__}"
  323|             )
  324| 
  325|         v = self.retest_min_depth_atr_fraction
  326|         if isinstance(v, bool) or not isinstance(v, (int, float)):
  327|             raise ValueError(
  328|                 f"retest_min_depth_atr_fraction must be a real number, got {type(v).__name__}"
  329|             )
  330|         fv = float(v)
  331|         if not math.isfinite(fv):
  332|             raise ValueError(
  333|                 f"retest_min_depth_atr_fraction must be finite, got {v!r}"
  334|             )
  335|         if fv < 0.0:
  336|             raise ValueError(
  337|                 f"retest_min_depth_atr_fraction must be >= 0 (ATR-relative floor), got {fv}"
  338|             )
  339| 
  340|         # [PLAN-002] weight vectors: coerce list→tuple (JSON arrays), then fail-closed.
  341|         for key in ("risk_score_weights", "score_component_weights"):
  342|             w = getattr(self, key)
  343|             if not isinstance(w, (list, tuple)):
  344|                 raise ValueError(f"{key} must be a 4-element list/tuple, got {type(w).__name__}")
  345|             if len(w) != 4:
  346|                 raise ValueError(f"{key} must have exactly 4 components, got {len(w)}")
  347|             coerced = []
  348|             for i, c in enumerate(w):
  349|                 if isinstance(c, bool) or not isinstance(c, (int, float)):
  350|                     raise ValueError(f"{key}[{i}] must be a real number, got {type(c).__name__}")
  351|                 fc = float(c)
  352|                 if not math.isfinite(fc):
  353|                     raise ValueError(f"{key}[{i}] must be finite, got {c!r}")
  354|                 if fc < 0.0:
  355|                     raise ValueError(f"{key}[{i}] must be >= 0, got {fc}")
  356|                 coerced.append(fc)
  357|             # frozen dataclass — coercion via object.__setattr__ (standard __post_init__ pattern)
  358|             object.__setattr__(self, key, tuple(coerced))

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


============================== PACKET A-0073 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: A-0073 (tier A) - root config_layer.state_topology:graphs_equal
- Intended behaviour (spec):
  [config_layer] (authority: CLAUDE.md 4.0, 6.5)
  - ACTIVE_VERSION is the only runtime truth; a missing/unknown key must fail fast (RuntimeError / ValueError), never silently default.
  - Config reads use strict _require-style accessors; soft `.get(key, literal)` for new behavioural knobs is deprecated.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): graphs_equal
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### config_layer.state_topology:graphs_equal  (src/config_layer/state_topology.py:113-123)
  113| def graphs_equal(
  114|     a: Mapping[CRTState, Sequence[CRTState]],
  115|     b: Mapping[CRTState, Sequence[CRTState]],
  116| ) -> bool:
  117|     """Set-equality of edges (order of targets ignored)."""
  118|     if set(a) != set(b):
  119|         return False
  120|     for k in a:
  121|         if set(a[k]) != set(b[k]):
  122|             return False
  123|     return True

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

