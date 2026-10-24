EPIC-86 TIER D batch 74 (wave D2): 12 flows, ~1478 lines.
TIER D SCOPE: these are thin script wrappers. Review ONLY argv -> call meaning: wrong default, wrong path, wrong unit passed, wrong function called, silent swallow. Do NOT review the internals of callee functions outside the code shown. Reply per flow with the table, then 'Need to see'. Do not re-report KNOWN items.


============================== PACKET D-0362 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0362 (tier D) - root scripts.misc.trade_replay_validator:validate_all
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): validate_all -> replay_single_trade -> _trade_field -> _normalize_direction -> _candle_field -> classify_outcome
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.misc.trade_replay_validator:validate_all  (scripts/misc/trade_replay_validator.py:347-425)
  347| def validate_all(
  348|     trades: List[Dict[str, Any]],
  349|     all_candles: Dict[str, List[Dict[str, Any]]],
  350| ) -> pd.DataFrame:
  351|     """
  352|     Validate all trades and flatten them into a dataset_builder-compatible DataFrame.
  353| 
  354|     Emits a REPLAY_BATCH_SUMMARY integrity event at the end with aggregate
  355|     counters: replay_consistent_count, replay_mismatch_count, error_count.
  356|     """
  357|     if not trades:
  358|         return pd.DataFrame()
  359| 
  360|     results: List[Dict[str, Any]] = []
  361|     for trade in trades:
  362|         trade_id = trade.get("trade_id")
  363|         candles = all_candles.get(trade_id, [])
  364|         results.append(replay_single_trade(trade, candles))
  365| 
  366|     # Separate valid replays from errors to ensure DataFrame integrity.
  367|     valid_results = [r for r in results if "error" not in r]
  368|     error_count   = len(results) - len(valid_results)
  369| 
  370|     if not valid_results:
  371|         log.error("No valid trades processed. Returning empty DataFrame.")
  372|         emit_integrity_event(
  373|             "REPLAY_BATCH_SUMMARY",
  374|             Severity.WARNING,
  375|             "trade_replay_validator",
  376|             {
  377|                 "trades_total":          len(trades),
  378|                 "replay_consistent":     0,
  379|                 "replay_mismatch":       0,
  380|                 "error_count":           error_count,
  381|             },
  382|         )
  383|         return pd.DataFrame()
  384| 
  385|     consistent_count = sum(1 for r in valid_results if r.get("replay_consistent"))
  386|     mismatch_count   = len(valid_results) - consistent_count
  387| 
  388|     df = pd.DataFrame(valid_results)
  389| 
  390|     # Flatten nested fields for dataset_builder compatibility.
  391|     features_df = pd.json_normalize(df["features"])
  392|     outcome_df  = pd.json_normalize(df["outcome"])
  393| 
  394|     # replay_path is dict-typed; flatten with a prefix to avoid column collisions.
  395|     replay_path_df = pd.json_normalize(df["replay_path"]).add_prefix("replay_")
  396| 
  397|     final_df = pd.concat(
  398|         [
  399|             df.drop(columns=["features", "outcome", "replay_path"]),
  400|             features_df,
  401|             outcome_df,
  402|             replay_path_df,
  403|         ],
  404|         axis=1,
  405|     )
  406| 
  407|     os.makedirs("logs", exist_ok=True)
  408|     export_path = "logs/validator_dataset.csv"
  409|     final_df.to_csv(export_path, index=False)
  410|     log.info("Dataset exported to %s (%d rows)", export_path, len(final_df))
  411| 
  412|     emit_integrity_event(
  413|         "REPLAY_BATCH_SUMMARY",
  414|         Severity.INFO if mismatch_count == 0 and error_count == 0 else Severity.WARNING,
  415|         "trade_replay_validator",
  416|         {
  417|             "trades_total":      len(trades),
  418|             "replay_consistent": consistent_count,
  419|             "replay_mismatch":   mismatch_count,
  420|             "error_count":       error_count,
  421|             "export_path":       export_path,
  422|         },
  423|     )
  424| 
  425|     return final_df

### scripts.misc.trade_replay_validator:replay_single_trade  (scripts/misc/trade_replay_validator.py:109-344)
  109| def replay_single_trade(
  110|     trade: Dict[str, Any],
  111|     candles: List[Dict[str, Any]],
  112| ) -> Dict[str, Any]:
  113|     """
  114|     Deterministically replay one trade against its candle stream.
  115| 
  116|     The trade dict must carry entry_price, sl_price, tp1_price, tp2_price, and
  117|     direction in addition to its identity fields. Candles must be ordered and
  118|     expose high/low/close (with timestamp recommended).
  119| 
  120|     On any integrity failure (missing fields, no candles, zero risk) the
  121|     function emits an integrity event and returns an error row — it never
  122|     raises, so ``validate_all`` can aggregate cleanly.
  123|     """
  124|     trade_id = _trade_field(trade, "trade_id") or "UNKNOWN"
  125| 
  126|     # ── 1. Required-field validation (fail-closed; alias-aware) ─────────────
  127|     resolved = {k: _trade_field(trade, k) for k in REQUIRED_TRADE_FIELDS}
  128|     missing = [k for k, v in resolved.items() if v is None]
  129|     if missing:
  130|         emit_integrity_event(
  131|             "REPLAY_TRADE_INCOMPLETE",
  132|             Severity.ERROR,
  133|             "trade_replay_validator",
  134|             {"trade_id": trade_id, "missing_fields": missing},
  135|         )
  136|         return {
  137|             "error":          "incomplete_trade",
  138|             "trade_id":       trade_id,
  139|             "missing_fields": missing,
  140|         }
  141| 
  142|     # ── 2. Candle stream validation ────────────────────────────────────────
  143|     if not candles:
  144|         emit_integrity_event(
  145|             "REPLAY_NO_CANDLES",
  146|             Severity.ERROR,
  147|             "trade_replay_validator",
  148|             {"trade_id": trade_id},
  149|         )
  150|         return {"error": "no_candles", "trade_id": trade_id}
  151| 
  152|     direction = _normalize_direction(resolved["direction"])
  153|     if direction is None:
  154|         emit_integrity_event(
  155|             "REPLAY_TRADE_INCOMPLETE",
  156|             Severity.ERROR,
  157|             "trade_replay_validator",
  158|             {"trade_id": trade_id, "missing_fields": ["direction"], "raw": str(resolved["direction"])},
  159|         )
  160|         return {
  161|             "error":          "incomplete_trade",
  162|             "trade_id":       trade_id,
  163|             "missing_fields": ["direction"],
  164|         }
  165| 
  166|     try:
  167|         entry_price = float(resolved["entry_price"])
  168|         sl_price    = float(resolved["sl_price"])
  169|         tp1_price   = float(resolved["tp1_price"])
  170|         tp2_price   = float(resolved["tp2_price"])
  171|     except (TypeError, ValueError):
  172|         emit_integrity_event(
  173|             "REPLAY_TRADE_INCOMPLETE",
  174|             Severity.ERROR,
  175|             "trade_replay_validator",
  176|             {"trade_id": trade_id, "missing_fields": ["entry/sl/tp1/tp2 not float-castable"]},
  177|         )
  178|         return {"error": "incomplete_trade", "trade_id": trade_id}
  179| 
  180|     risk = abs(entry_price - sl_price)
  181|     if risk == 0:
  182|         emit_integrity_event(
  183|             "REPLAY_ZERO_RISK",
  184|             Severity.ERROR,
  185|             "trade_replay_validator",
  186|             {"trade_id": trade_id, "entry_price": entry_price, "sl_price": sl_price},
  187|         )
  188|         return {"error": "zero_risk", "trade_id": trade_id}
  189| 
  190|     # ── 3. Deterministic forward simulation ────────────────────────────────
  191|     tp1_hit            = False
  192|     sl_effective       = sl_price
  193|     exit_price: Optional[float] = None
  194|     exit_reason: Optional[str]  = None
  195|     tp1_hit_at_index: Optional[int] = None
  196|     exit_index: Optional[int]       = None
  197|     exit_timestamp: Optional[Any]   = None
  198|     candles_processed = 0
  199| 
  200|     for idx, candle in enumerate(candles):
  201|         candles_processed += 1
  202|         high = _candle_field(candle, "high", "h", "High")
  203|         low  = _candle_field(candle, "low",  "l", "Low")
  204|         close = _candle_field(candle, "close", "c", "Close")
  205|         if high is None or low is None:
  206|             # Missing OHLC on a candle is itself an integrity event — but we
  207|             # don't bail out, we just skip the bar (matches BacktestRunner
  208|             # robustness behavior). Visibility goes through the events log.
  209|             emit_integrity_event(
  210|                 "REPLAY_CANDLE_INCOMPLETE",
  211|                 Severity.WARNING,
  212|                 "trade_replay_validator",
  213|                 {"trade_id": trade_id, "candle_index": idx, "candle_keys": list(candle.keys())},
  214|             )
  215|             continue
  216| 
  217|         if direction == "LONG":
  218|             # Pessimistic SL-first (matches BacktestRunner ordering).
  219|             if low <= sl_effective:
  220|                 exit_price  = sl_effective
  221|                 exit_reason = "SL-BE" if tp1_hit else "SL"
  222|                 exit_index  = idx
  223|                 exit_timestamp = candle.get("timestamp") or candle.get("ts")
  224|                 break
  225|             if high >= tp2_price:
  226|                 exit_price  = tp2_price
  227|                 exit_reason = "TP2"
  228|                 exit_index  = idx
  229|                 exit_timestamp = candle.get("timestamp") or candle.get("ts")
  230|                 break
  231|             if (not tp1_hit) and high >= tp1_price:
  232|                 tp1_hit          = True
  233|                 tp1_hit_at_index = idx
  234|                 sl_effective     = entry_price  # break-even move
  235|         else:  # SHORT (mirrored)
  236|             if high >= sl_effective:
  237|                 exit_price  = sl_effective
  238|                 exit_reason = "SL-BE" if tp1_hit else "SL"
  239|                 exit_index  = idx
  240|                 exit_timestamp = candle.get("timestamp") or candle.get("ts")
  241|                 break
  242|             if low <= tp2_price:
  243|                 exit_price  = tp2_price
  244|                 exit_reason = "TP2"
  245|                 exit_index  = idx
  246|                 exit_timestamp = candle.get("timestamp") or candle.get("ts")
  247|                 break
  248|             if (not tp1_hit) and low <= tp1_price:
  249|                 tp1_hit          = True
  250|                 tp1_hit_at_index = idx
  251|                 sl_effective     = entry_price
  252| 
  253|     # No exit within the candle window → timeout at last close.
  254|     if exit_price is None:
  255|         last = candles[-1]
  256|         last_close = _candle_field(last, "close", "c", "Close")
  257|         if last_close is None:
  258|             # Total candle blackout — escalate.
  259|             emit_integrity_event(
  260|                 "REPLAY_NO_VALID_CLOSE",
  261|                 Severity.ERROR,
  262|                 "trade_replay_validator",
  263|                 {"trade_id": trade_id, "candle_count": len(candles)},
  264|             )
  265|             return {"error": "no_valid_close", "trade_id": trade_id}
  266|         exit_price     = last_close
  267|         exit_reason    = "TIMEOUT"
  268|         exit_index     = len(candles) - 1
  269|         exit_timestamp = last.get("timestamp") or last.get("ts")
  270| 
  271|     # ── 4. RR recomputation ────────────────────────────────────────────────
  272|     sign = 1.0 if direction == "LONG" else -1.0
  273|     recomputed_rr = sign * (exit_price - entry_price) / risk
  274| 
  275|     # ── 5. Mismatch detection ──────────────────────────────────────────────
  276|     original_rr = float(trade.get("pnl_rr_net", 0.0) or 0.0)
  277|     rr_delta = recomputed_rr - original_rr
  278|     replay_consistent = abs(rr_delta) <= MAX_RR_DELTA
  279| 
  280|     if not replay_consistent:
  281|         emit_integrity_event(
  282|             "REPLAY_MISMATCH",
  283|             Severity.WARNING,
  284|             "trade_replay_validator",
  285|             {
  286|                 "trade_id":              trade_id,
  287|                 "expected_rr":           original_rr,
  288|                 "recomputed_rr":         recomputed_rr,
  289|                 "delta":                 rr_delta,
  290|                 "original_exit_reason":  trade.get("exit_reason"),
  291|                 "replayed_exit_reason":  exit_reason,
  292|             },
  293|         )
  294| 
  295|     has_hit_tp1 = bool(tp1_hit) or (exit_reason == "TP2")
  296|     diff = recomputed_rr - original_rr
  297|     is_match = math.isclose(recomputed_rr, original_rr, abs_tol=0.01)
  298| 
  299|     return {
  300|         # ── identity ────────────────────────────────────────────────────
  301|         "trade_id": trade_id,
  302| 
  303|         # ── validation (back-compat keys) ───────────────────────────────
  304|         "recomputed_rr": recomputed_rr,
  305|         "original_rr":   original_rr,
  306|         "diff":          diff,
  307|         "is_match":      is_match,
  308| 
  309|         # ── replay verdict (new) ────────────────────────────────────────
  310|         "replay_consistent": replay_consistent,
  311|         "rr_delta":          rr_delta,
  312| 
  313|         # ── execution trace ─────────────────────────────────────────────
  314|         "exit_reason":       exit_reason,
  315|         "candles_processed": candles_processed,
  316|         "tp1_hit":           has_hit_tp1,
  317|         "tp2_hit":           (exit_reason == "TP2"),
  318| 
  319|         # ── replay metadata (new) ───────────────────────────────────────
  320|         "replay_path": {
  321|             "candles_processed":     candles_processed,
  322|             "tp1_hit_at_index":      tp1_hit_at_index,
  323|             "exit_index":            exit_index,
  324|             "exit_timestamp":        exit_timestamp,
  325|             "exit_reason_replayed":  exit_reason,
  326|         },
  327| 
  328|         # ── feature snapshot (preserved, mapped directly) ───────────────
  329|         "features": {
  330|             "retest_depth":     trade.get("retest_depth", 0.0),
  331|             "body_ratio":       trade.get("body_ratio", 0.0),
  332|             "disp_str":         trade.get("disp_str", 0.0),
  333|             "atr_vol":          trade.get("atr_vol"),
  334|             "session":          trade.get("session"),
  335|             "double_confirmed": trade.get("double_confirmed"),
  336|         },
  337| 
  338|         # ── outcome labels (for training) ───────────────────────────────
  339|         "outcome": {
  340|             "rr":        recomputed_rr,
  341|             "class":     classify_outcome(exit_reason or "UNKNOWN"),
  342|             "is_winner": recomputed_rr > 0,
  343|         },
  344|     }

### scripts.misc.trade_replay_validator:_trade_field  (scripts/misc/trade_replay_validator.py:60-65)
   60| def _trade_field(trade: Dict[str, Any], canonical: str) -> Any:
   61|     """Resolve a canonical trade field from any of its accepted aliases."""
   62|     for key in _TRADE_FIELD_ALIASES.get(canonical, (canonical,)):
   63|         if key in trade and trade[key] is not None:
   64|             return trade[key]
   65|     return None

### scripts.misc.trade_replay_validator:_normalize_direction  (scripts/misc/trade_replay_validator.py:81-93)
   81| def _normalize_direction(value: Any) -> Optional[str]:
   82|     """Return canonical 'LONG' / 'SHORT' or None if uninterpretable."""
   83|     if value is None:
   84|         return None
   85|     try:
   86|         s = str(value).strip().upper()
   87|     except Exception:  # noqa: BLE001
   88|         return None
   89|     if s in ("LONG", "BUY", "1", "+1"):
   90|         return "LONG"
   91|     if s in ("SHORT", "SELL", "-1"):
   92|         return "SHORT"
   93|     return None

### scripts.misc.trade_replay_validator:_candle_field  (scripts/misc/trade_replay_validator.py:96-106)
   96| def _candle_field(candle: Dict[str, Any], *keys: str) -> Optional[float]:
   97|     """First non-None numeric field from candle for any of the given keys."""
   98|     for k in keys:
   99|         v = candle.get(k)
  100|         if v is None:
  101|             continue
  102|         try:
  103|             return float(v)
  104|         except (TypeError, ValueError):
  105|             continue
  106|     return None

### scripts.misc.trade_replay_validator:classify_outcome  (scripts/misc/trade_replay_validator.py:68-78)
   68| def classify_outcome(exit_reason: str) -> str:
   69|     """Classifies raw engine exit reasons into standardized ML labels."""
   70|     if exit_reason == "TP2":
   71|         return "TP2"
   72|     elif exit_reason in ("SL-BE", "TP1_BE"):  # Catching common BE variations
   73|         return "TP1_BE"
   74|     elif exit_reason in ("SL", "STOPPED"):
   75|         return "SL"
   76|     elif exit_reason == "TIMEOUT":
   77|         return "TIMEOUT"
   78|     return "OTHER"
STUBS (callees outside this flow - signature + first docstring line only)
- utils.integrity_events:emit_integrity_event  src/utils/integrity_events.py:50  `def emit_integrity_event(`  - Append one integrity event to logs/integrity_events.jsonl.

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


============================== PACKET D-0363 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0363 (tier D) - root scripts.multi_llm.initiate_plan:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): write_prompt -> _role_block -> append_ledger [i]
- Called from: scripts.multi_llm.initiate_plan:initiate_one

CODE (only these functions are under review; STUBS are context only)
### scripts.multi_llm.initiate_plan:write_prompt  (scripts/multi_llm/initiate_plan.py:246-275)
  246| def write_prompt(
  247|     out_dir: Path,
  248|     model: str,
  249|     cycle_id: str,
  250|     focus: str,
  251|     proposal_rel: str,
  252|     meta: dict,
  253|     prompt_path: Path | None = None,
  254| ) -> Path:
  255|     src = prompt_path or PROMPT_MASTER
  256|     master = src.read_text(encoding="utf-8") if src.is_file() else (
  257|         "Design a PROPOSAL using the CONTEXT_BUNDLE. Role: {{ROLE_BLOCK}}\n"
  258|     )
  259|     text = master
  260|     text = text.replace("{{ROLE_BLOCK}}", _role_block(model, meta))
  261|     text = text.replace("{{CYCLE_ID}}", cycle_id)
  262|     text = text.replace("{{FOCUS}}", focus or "(none — use phased plan next grant)")
  263|     text = text.replace("{{PROPOSAL_PATH}}", proposal_rel)
  264|     text = text.replace("{{MODEL}}", model)
  265| 
  266|     header = (
  267|         f"# PROMPT_FOR_{model.upper()}\n\n"
  268|         f"Cycle: `{cycle_id}` · Generated: {_utc_now()}\n\n"
  269|         f"**Paste this prompt + CONTEXT_BUNDLE.md into {model}.**\n\n"
  270|         f"Output must update `{proposal_rel}` content (return full filled PROPOSAL markdown).\n\n"
  271|         "---\n\n"
  272|     )
  273|     path = out_dir / f"PROMPT_FOR_{model.upper()}.md"
  274|     path.write_text(header + text, encoding="utf-8")
  275|     return path

### scripts.multi_llm.initiate_plan:_role_block  (scripts/multi_llm/initiate_plan.py:237-243)
  237| def _role_block(model: str, meta: dict) -> str:
  238|     return (
  239|         f"**Model:** `{model}`\n"
  240|         f"**Research role:** `{meta['role']}`\n"
  241|         f"**author_role:** `{meta['author_role']}`\n\n"
  242|         f"**Role-specific instruction:**\n{meta['task_hint']}\n"
  243|     )

### scripts.multi_llm.initiate_plan:append_ledger  (scripts/multi_llm/initiate_plan.py:278-301)
  278| def append_ledger(
  279|     model: str, cycle_id: str, proposal_rel: str, out_dir_rel: str, kind: str = "PROPOSAL"
  280| ) -> None:
  281|     line = {
  282|         "schema_version": "1.0",
  283|         "package_id": f"{cycle_id}-{_KIND_ABBR[kind]}-{model.upper()}-INIT",
  284|         "kind": kind,
  285|         "cycle_id": cycle_id,
  286|         "created_at": _utc_now(),
  287|         "author_role": "system",
  288|         "author_model": "initiate_plan.py",
  289|         "claim_type": "process",
  290|         "summary": f"Initiated plan package for model={model}; {kind} stub awaiting model fill.",
  291|         "binds": {
  292|             "phase": "P0/P6.A",
  293|             "promise_rung_max_claim": "PL-0",
  294|             "entrypoint": "scripts/multi_llm/initiate_plan.py",
  295|         },
  296|         "artifact_paths": [proposal_rel, out_dir_rel],
  297|         "status": "PROPOSED",
  298|         "notes": f"model={model} kind={kind}",
  299|     }
  300|     with LEDGER.open("a", encoding="utf-8") as f:
  301|         f.write(json.dumps(line, ensure_ascii=False) + "\n")
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.multi_llm.initiate_plan:_utc_now  scripts/multi_llm/initiate_plan.py:89  `def _utc_now() -> str:`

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


============================== PACKET D-0367 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0367 (tier D) - root scripts.research._build_xauusd_library_and_eval:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.research] (authority: CLAUDE.md 6.5 (Authority Ladder), MEASUREMENT_CONTRACT.md; F-019, F-022, F-025, F-035, F-082, F-083, F-119, F-120)
  - Research authority only: a script result is information, never fusion/production authority (CLAUDE.md 6.5 Authority Ladder).
  - Corpora are read through the Corpus SSOT (corpus_store.load -> AdmittedCorpus); corpus identity is derived from the bytes consumed, not asserted as a hard-coded hash (F-119). Timestamps are canonical UTC; a configured clock identity is required, never inferred (F-120).
  - Outcomes are derived through forward_walk / multi_tp_walk under the governing exit (intrabar_fixed), not read from opportunities.jsonl, which is a DETECTION stream (F-022, F-088).
  - Cost basis is per asset class: the 12bps flat default is the crypto/FX research standard; XAUUSD/METALS uses the measured component cost model (SEM-015) and adverse stop fill (SEM-016) behind default-off gates (F-082). A wrapper must pass the cost basis its contract declares.
  - A sealed measurement contract (MC-*) declares splits, controls and evidence artifacts; a driver that does not execute a declared control/OOS split is a silent gap (F-083).
  - XAUUSD-only probes read data/mt5/XAUUSD_M15.csv; crypto majors are BNB/ETH/BTC/SOL; units: _pct vs fraction and close-relative atr vs price-unit atr*close (FM-074) must not be mixed (F-072, F-111).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): write_evaluation_md -> compute_calibration -> compute_auc -> compute_ic
- Called from: scripts.research._build_xauusd_library_and_eval:main

CODE (only these functions are under review; STUBS are context only)
### scripts.research._build_xauusd_library_and_eval:write_evaluation_md  (scripts/research/_build_xauusd_library_and_eval.py:250-377)
  250| def write_evaluation_md(traces: list[dict], path: str):
  251|     all_eng = [t for t in traces if has_engines(t)]
  252|     n = len(all_eng)
  253| 
  254|     lines = [
  255|         "# XAUUSD Engine Descriptive Evaluation",
  256|         "",
  257|         BANNER,
  258|         "",
  259|         f"Evaluated on **{n}** traces with engine scores (out of {len(traces)} total).",
  260|         "",
  261|         "---",
  262|         "## 1. Score Distributions",
  263|         "",
  264|         "| Engine | Mean | Std | Min | P25 | P50 | P75 | Max |",
  265|         "|--------|-----|-----|-----|-----|-----|-----|-----|",
  266|     ]
  267|     for name, key in [("CRT", "engine_crt_score"), ("Gaussian", "engine_gaussian_score"),
  268|                        ("Zone", "engine_zone_score"), ("RR", "engine_rr_score"),
  269|                        ("Fusion", "fusion_composite")]:
  270|         vals = [t[key] for t in all_eng if t.get(key) is not None]
  271|         if vals:
  272|             arr = np.array(vals)
  273|             lines.append(
  274|                 f"| {name} | {np.mean(arr):.4f} | {np.std(arr):.4f} | {np.min(arr):.4f} | "
  275|                 f"{np.percentile(arr, 25):.4f} | {np.percentile(arr, 50):.4f} | "
  276|                 f"{np.percentile(arr, 75):.4f} | {np.max(arr):.4f} |"
  277|             )
  278| 
  279|     lines.extend(["", "---", "## 2. Pairwise Agreement (Pearson r)", "", "| Engine A | Engine B | r |", "|---|---|---|"])
  280|     eng_pairs = [("CRT", "engine_crt_score"), ("Gaussian", "engine_gaussian_score"),
  281|                  ("Zone", "engine_zone_score"), ("RR", "engine_rr_score")]
  282|     for i, (n1, k1) in enumerate(eng_pairs):
  283|         for n2, k2 in eng_pairs[i+1:]:
  284|             a1, a2 = np.array([t[k1] for t in all_eng]), np.array([t[k2] for t in all_eng])
  285|             if np.std(a1) > 0 and np.std(a2) > 0:
  286|                 lines.append(f"| {n1} | {n2} | {float(np.corrcoef(a1, a2)[0, 1]):.4f} |")
  287| 
  288|     lines.extend(["", "---", "## 3. Direction Agreement", "", "| Configuration | Count | Pct |", "|---|---|---|"])
  289|     crt_dir = np.array([t["engine_crt_score"] >= 0.5 for t in all_eng])
  290|     gauss_dir = np.array([t["engine_gaussian_score"] >= 0.5 for t in all_eng])
  291|     zone_dir = np.array([t["engine_zone_score"] >= 0.5 for t in all_eng])
  292|     rr_dir = np.array([t["engine_rr_score"] >= 0.5 for t in all_eng])
  293|     all4 = int(np.sum(crt_dir & gauss_dir & zone_dir & rr_dir))
  294|     any3 = int(np.sum((crt_dir.astype(int) + gauss_dir.astype(int) + zone_dir.astype(int) + rr_dir.astype(int)) >= 3))
  295|     any2 = int(np.sum((crt_dir.astype(int) + gauss_dir.astype(int) + zone_dir.astype(int) + rr_dir.astype(int)) >= 2))
  296|     lines.append(f"| All 4 agree | {all4} | {100*all4/n:.1f}% |")
  297|     lines.append(f"| >=3 agree | {any3} | {100*any3/n:.1f}% |")
  298|     lines.append(f"| >=2 agree | {any2} | {100*any2/n:.1f}% |")
  299| 
  300|     # 4. Calibration
  301|     lines.extend(["", "---", "## 4. Calibration (binned score vs win rate)", ""])
  302|     for name, key in [("CRT", "engine_crt_score"), ("Gaussian", "engine_gaussian_score"),
  303|                        ("Zone", "engine_zone_score"), ("RR", "engine_rr_score"),
  304|                        ("Fusion", "fusion_composite")]:
  305|         cal = compute_calibration(all_eng, key)
  306|         lines.append(f"### {name}\n| Score bin | N | Win rate |\n|---|---|---|")
  307|         for c in cal:
  308|             wr = f"{c['win_rate']:.3f}" if c['win_rate'] is not None else "N/A"
  309|             lines.append(f"| {c['bin']} | {c['n']} | {wr} |")
  310|         lines.append("")
  311| 
  312|     # 5. Discrimination
  313|     lines.extend(["---", "## 5. Discrimination Metrics", "", "| Engine | AUC | IC (Spearman) |", "|---|---|---|"])
  314|     for name, key in [("CRT", "engine_crt_score"), ("Gaussian", "engine_gaussian_score"),
  315|                        ("Zone", "engine_zone_score"), ("RR", "engine_rr_score"),
  316|                        ("Fusion", "fusion_composite")]:
  317|         lines.append(f"| {name} | {compute_auc(all_eng, key):.4f} | {compute_ic(all_eng, key):.4f} |")
  318| 
  319|     # 6. Coverage
  320|     lines.extend(["", "---", "## 6. Coverage (fraction above gate threshold)", "",
  321|                   "| Engine | Threshold | Above | Pct |", "|---|---|---|"])
  322|     for name, key, thresh in [("CRT", "engine_crt_score", 0.5),
  323|                                ("Gaussian", "engine_gaussian_score", 0.5),
  324|                                ("Zone", "engine_zone_score", 0.5),
  325|                                ("RR", "engine_rr_score", 0.5),
  326|                                ("Fusion", "fusion_composite", 0.5)]:
  327|         vals = [t[key] for t in all_eng if t.get(key) is not None]
  328|         above = sum(1 for v in vals if v >= thresh)
  329|         lines.append(f"| {name} | {thresh} | {above} | {100*above/len(vals):.1f}% |")
  330| 
  331|     # 7. Disagreement profiling
  332|     lines.extend(["", "---", "## 7. Disagreement Profile", "",
  333|                   "High-disagreement traces (engine_disagreement > 0.35):"])
  334|     high_d = [t for t in all_eng if t.get("engine_disagreement", 0) > 0.35]
  335|     lines.append(f"Count: {len(high_d)} / {n} ({100*len(high_d)/n:.1f}%)")
  336|     if high_d:
  337|         lines.append("\n### Feature comparison: high-disagreement vs all traces")
  338|         lines.append("| Feature | High-Disagreement Mean | All Traces Mean | Diff |")
  339|         lines.append("|---|---|---|---|")
  340|         for feat in ["body_ratio", "disp_strength", "retest_depth", "atr", "rsi_14",
  341|                       "volume_ratio", "sweep_detected", "trend_bias", "momentum_score"]:
  342|             hd_vals = [get_feature_dict(t).get(feat, 0) for t in high_d]
  343|             all_vals = [get_feature_dict(t).get(feat, 0) for t in all_eng]
  344|             hd_mean, all_mean = float(np.mean(hd_vals)), float(np.mean(all_vals))
  345|             lines.append(f"| {feat} | {hd_mean:.4f} | {all_mean:.4f} | {hd_mean - all_mean:+.4f} |")
  346| 
  347|     # 8. Pre-existing finding alignment
  348|     lines.extend(["", "---", "## 8. Alignment with Pre-existing Findings", "",
  349|                   "### F-036 (Zone non-pivotal)", "",
  350|                   f"Zone AUC vs outcome: {compute_auc(all_eng, 'engine_zone_score'):.4f} (F-036 predicts non-pivotal)",
  351|                   "",
  352|                   "### F-037 (CRT-only spine)",
  353|                   f"CRT AUC vs outcome: {compute_auc(all_eng, 'engine_crt_score'):.4f} (F-037: CRT-only spine in backtest)",
  354|                   "",
  355|                   "### F-044 (RR confidence gate mis-scaled)",
  356|                   f"RR AUC vs outcome: {compute_auc(all_eng, 'engine_rr_score'):.4f} (F-044: gate mis-scaled, not model)",
  357|                   "",
  358|                   "### F-019...F-042 (cross-asset null)",
  359|                   f"Fusion AUC vs outcome: {compute_auc(all_eng, 'fusion_composite'):.4f} (cross-asset null predicts AUC~0.5)",
  360|                   ""])
  361| 
  362|     # 9. Engine by family
  363|     lines.extend(["---", "## 9. Engine Performance by Family", "",
  364|                   "| Family | N | CRT AUC | Gaussian AUC | Zone AUC | RR AUC | Fusion AUC |", "|---|---|---|---|---|---|---|"])
  365|     for family in ["expansion_breakout", "mean_reversion"]:
  366|         fam_traces = [t for t in all_eng if t["family"] == family]
  367|         if fam_traces:
  368|             lines.append(f"| {family} | {len(fam_traces)} | "
  369|                          f"{compute_auc(fam_traces, 'engine_crt_score'):.4f} | "
  370|                          f"{compute_auc(fam_traces, 'engine_gaussian_score'):.4f} | "
  371|                          f"{compute_auc(fam_traces, 'engine_zone_score'):.4f} | "
  372|                          f"{compute_auc(fam_traces, 'engine_rr_score'):.4f} | "
  373|                          f"{compute_auc(fam_traces, 'fusion_composite'):.4f} |")
  374| 
  375|     with open(path, "w", encoding="utf-8") as f:
  376|         f.write("\n".join(lines))
  377|     log.info("Wrote evaluation to %s", path)

### scripts.research._build_xauusd_library_and_eval:compute_calibration  (scripts/research/_build_xauusd_library_and_eval.py:211-225)
  211| def compute_calibration(traces: list[dict], engine_key: str, n_bins: int = 10) -> list[dict]:
  212|     scored = [(t[engine_key], t["outcome"] == "TP_HIT")
  213|               for t in traces if has_engines(t) and t[engine_key] is not None]
  214|     if not scored:
  215|         return []
  216|     scores, outcomes = zip(*scored)
  217|     bins = np.linspace(0, 1, n_bins + 1)
  218|     results = []
  219|     for i in range(n_bins):
  220|         lo, hi = bins[i], bins[i + 1]
  221|         mask = [(s >= lo if i == 0 else s > lo) and s <= hi for s in scores]
  222|         n = sum(mask)
  223|         win_rate = sum(o for o, m in zip(outcomes, mask) if m) / n if n >= 5 else None
  224|         results.append({"bin": f"{lo:.1f}-{hi:.1f}", "n": n, "win_rate": win_rate})
  225|     return results

### scripts.research._build_xauusd_library_and_eval:compute_auc  (scripts/research/_build_xauusd_library_and_eval.py:238-247)
  238| def compute_auc(traces: list[dict], engine_key: str) -> float:
  239|     pairs = [(t[engine_key], 1 if t["outcome"] == "TP_HIT" else 0)
  240|              for t in traces if has_engines(t) and t[engine_key] is not None]
  241|     if len(pairs) < 10:
  242|         return 0.0
  243|     from sklearn.metrics import roc_auc_score
  244|     try:
  245|         return float(roc_auc_score(*zip(*pairs)))
  246|     except Exception:
  247|         return 0.0

### scripts.research._build_xauusd_library_and_eval:compute_ic  (scripts/research/_build_xauusd_library_and_eval.py:228-235)
  228| def compute_ic(traces: list[dict], engine_key: str) -> float:
  229|     pairs = [(t[engine_key], 1 if t["outcome"] == "TP_HIT" else 0)
  230|              for t in traces if has_engines(t) and t[engine_key] is not None]
  231|     if len(pairs) < 10:
  232|         return 0.0
  233|     from scipy.stats import spearmanr
  234|     r, _ = spearmanr(*zip(*pairs))
  235|     return float(r) if not np.isnan(r) else 0.0
STUBS (callees outside this flow - signature + first docstring line only)
- scripts.research._build_xauusd_library_and_eval:has_engines  scripts/research/_build_xauusd_library_and_eval.py:57  `def has_engines(trace: dict) -> bool:`
- scripts.research._build_xauusd_library_and_eval:get_feature_dict  scripts/research/_build_xauusd_library_and_eval.py:43  `def get_feature_dict(trace: dict) -> dict:`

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


============================== PACKET D-0369 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0369 (tier D) - root scripts.research._enrich_xauusd_corpus:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.research] (authority: CLAUDE.md 6.5 (Authority Ladder), MEASUREMENT_CONTRACT.md; F-019, F-022, F-025, F-035, F-082, F-083, F-119, F-120)
  - Research authority only: a script result is information, never fusion/production authority (CLAUDE.md 6.5 Authority Ladder).
  - Corpora are read through the Corpus SSOT (corpus_store.load -> AdmittedCorpus); corpus identity is derived from the bytes consumed, not asserted as a hard-coded hash (F-119). Timestamps are canonical UTC; a configured clock identity is required, never inferred (F-120).
  - Outcomes are derived through forward_walk / multi_tp_walk under the governing exit (intrabar_fixed), not read from opportunities.jsonl, which is a DETECTION stream (F-022, F-088).
  - Cost basis is per asset class: the 12bps flat default is the crypto/FX research standard; XAUUSD/METALS uses the measured component cost model (SEM-015) and adverse stop fill (SEM-016) behind default-off gates (F-082). A wrapper must pass the cost basis its contract declares.
  - A sealed measurement contract (MC-*) declares splits, controls and evidence artifacts; a driver that does not execute a declared control/OOS split is a silent gap (F-083).
  - XAUUSD-only probes read data/mt5/XAUUSD_M15.csv; crypto majors are BNB/ETH/BTC/SOL; units: _pct vs fraction and close-relative atr vs price-unit atr*close (FM-074) must not be mixed (F-072, F-111).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> load_ohlcv -> run_feature_pipeline -> load_corpus -> enrich_trace
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research._enrich_xauusd_corpus:main  (scripts/research/_enrich_xauusd_corpus.py:98-157)
   98| def main():
   99|     log.info("=" * 60)
  100|     log.info("Phase 1: Enrich XAUUSD trace corpus with feature vectors")
  101|     log.info("=" * 60)
  102| 
  103|     # 1. Load OHLCV
  104|     df = load_ohlcv(OHLCV_PATH)
  105| 
  106|     # 2. Run feature pipeline
  107|     enriched_df = run_feature_pipeline(df)
  108| 
  109|     # 3. Load corpus
  110|     traces = load_corpus(CORPUS_PATH)
  111| 
  112|     # 4. Enrich each trace
  113|     enriched_count = 0
  114|     skipped_count = 0
  115|     for i, trace in enumerate(traces):
  116|         enriched = enrich_trace(trace, enriched_df)
  117|         if enriched["feature_open"] is not None:
  118|             enriched_count += 1
  119|         else:
  120|             skipped_count += 1
  121|         traces[i] = enriched
  122| 
  123|         if (i + 1) % 5000 == 0:
  124|             log.info("  Processed %d / %d traces (enriched=%d, skipped=%d)",
  125|                      i + 1, len(traces), enriched_count, skipped_count)
  126| 
  127|     log.info("Done: %d enriched, %d skipped out of %d total",
  128|              enriched_count, skipped_count, len(traces))
  129| 
  130|     # 5. Write enriched corpus
  131|     with open(OUTPUT_PATH, "w") as f:
  132|         for trace in traces:
  133|             f.write(json.dumps(trace, default=str) + "\n")
  134|     log.info("Wrote enriched corpus to %s", OUTPUT_PATH)
  135| 
  136|     # 6. Quick validation: compare per-outcome means to distributions.json
  137|     log.info("Validating against distributions.json...")
  138|     with open("results/research/trace_corpus/xauusd/distributions.json") as f:
  139|         dist = json.load(f)
  140| 
  141|     # Check a few features
  142|     for outcome in ["SL_HIT", "TP_HIT", "TIMEOUT"]:
  143|         outcome_traces = [t for t in traces if t["outcome"] == outcome]
  144|         if not outcome_traces:
  145|             continue
  146|         for feat in ["atr", "body_ratio", "rsi_14", "volume_ratio"]:
  147|             key = f"feature_{feat}"
  148|             vals = [t[key] for t in outcome_traces if t[key] is not None]
  149|             if not vals:
  150|                 continue
  151|             computed_mean = sum(vals) / len(vals)
  152|             stored_mean = dist["by_outcome"][outcome][feat]["mean"]
  153|             diff_pct = abs(computed_mean - stored_mean) / max(abs(stored_mean), 1e-9) * 100
  154|             log.info("  %s/%s: computed_mean=%.6f stored_mean=%.6f diff=%.2f%%",
  155|                      outcome, feat, computed_mean, stored_mean, diff_pct)
  156| 
  157|     log.info("Enrichment complete.")

### scripts.research._enrich_xauusd_corpus:load_ohlcv  (scripts/research/_enrich_xauusd_corpus.py:39-44)
   39| def load_ohlcv(path: str) -> pd.DataFrame:
   40|     """Load XAUUSD M15 CSV and return raw DataFrame."""
   41|     df = pd.read_csv(path)
   42|     df["timestamp"] = pd.to_datetime(df["timestamp"])
   43|     log.info("Loaded %d OHLCV rows from %s", len(df), path)
   44|     return df

### scripts.research._enrich_xauusd_corpus:run_feature_pipeline  (scripts/research/_enrich_xauusd_corpus.py:47-52)
   47| def run_feature_pipeline(df: pd.DataFrame) -> pd.DataFrame:
   48|     """Run the full FeaturePipeline and return enriched DataFrame."""
   49|     pipeline = FeaturePipeline(df)
   50|     enriched_df, vectors = pipeline.run()
   51|     log.info("FeaturePipeline produced %d enriched rows (38-dim vectors)", len(enriched_df))
   52|     return enriched_df

### scripts.research._enrich_xauusd_corpus:load_corpus  (scripts/research/_enrich_xauusd_corpus.py:55-60)
   55| def load_corpus(path: str) -> list[dict]:
   56|     """Load trace corpus as list of dicts."""
   57|     with open(path) as f:
   58|         traces = [json.loads(line) for line in f]
   59|     log.info("Loaded %d traces from %s", len(traces), path)
   60|     return traces

### scripts.research._enrich_xauusd_corpus:enrich_trace  (scripts/research/_enrich_xauusd_corpus.py:63-95)
   63| def enrich_trace(trace: dict, enriched_df: pd.DataFrame) -> dict:
   64|     """
   65|     Populate feature_* fields in a trace from the enriched DataFrame.
   66| 
   67|     The trace's entry_index maps to the original OHLCV row index.
   68|     After FeaturePipeline.finalize(), rows are dropped (warmup NaNs).
   69|     We need to map: original OHLCV index → enriched_df row.
   70| 
   71|     We do this by aligning on the 'timestamp' column.
   72|     """
   73|     entry_idx = trace["entry_index"]
   74|     entry_ts = trace["entry_timestamp"]
   75| 
   76|     # Find the row in enriched_df matching this timestamp
   77|     match = enriched_df[enriched_df["timestamp"] == entry_ts]
   78|     if len(match) == 0:
   79|         log.warning("No enriched row for trace %s at %s (idx=%d)", trace["trade_id"], entry_ts, entry_idx)
   80|         return trace
   81| 
   82|     row = match.iloc[0]
   83| 
   84|     # Map canonical feature names to feature_* keys
   85|     feature_prefix = "feature_"
   86|     for feat_name in CANONICAL_FEATURES:
   87|         key = f"{feature_prefix}{feat_name}"
   88|         if key in trace:
   89|             val = row.get(feat_name)
   90|             if val is not None and not (isinstance(val, float) and np.isnan(val)):
   91|                 trace[key] = float(val) if isinstance(val, (np.floating, float)) else int(val) if isinstance(val, (np.integer, int)) else val
   92|             else:
   93|                 trace[key] = None
   94| 
   95|     return trace
STUBS (callees outside this flow - signature + first docstring line only)
- features.feature_pipeline:FeaturePipeline.__init__  src/features/feature_pipeline.py:443  `def __init__(`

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


============================== PACKET D-0374 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0374 (tier D) - root scripts.research.ablate_zone_thr_xauusd_fusion:_InjectZoneThr.__enter__
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.research] (authority: CLAUDE.md 6.5 (Authority Ladder), MEASUREMENT_CONTRACT.md; F-019, F-022, F-025, F-035, F-082, F-083, F-119, F-120)
  - Research authority only: a script result is information, never fusion/production authority (CLAUDE.md 6.5 Authority Ladder).
  - Corpora are read through the Corpus SSOT (corpus_store.load -> AdmittedCorpus); corpus identity is derived from the bytes consumed, not asserted as a hard-coded hash (F-119). Timestamps are canonical UTC; a configured clock identity is required, never inferred (F-120).
  - Outcomes are derived through forward_walk / multi_tp_walk under the governing exit (intrabar_fixed), not read from opportunities.jsonl, which is a DETECTION stream (F-022, F-088).
  - Cost basis is per asset class: the 12bps flat default is the crypto/FX research standard; XAUUSD/METALS uses the measured component cost model (SEM-015) and adverse stop fill (SEM-016) behind default-off gates (F-082). A wrapper must pass the cost basis its contract declares.
  - A sealed measurement contract (MC-*) declares splits, controls and evidence artifacts; a driver that does not execute a declared control/OOS split is a silent gap (F-083).
  - XAUUSD-only probes read data/mt5/XAUUSD_M15.csv; crypto majors are BNB/ETH/BTC/SOL; units: _pct vs fraction and close-relative atr vs price-unit atr*close (FM-074) must not be mixed (F-072, F-111).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _InjectZoneThr.__enter__ -> _InjectZoneThr.__exit__ [i] -> main [i] -> _selfcheck -> _InjectZoneThr.__init__
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.ablate_zone_thr_xauusd_fusion:_InjectZoneThr.__enter__  (scripts/research/ablate_zone_thr_xauusd_fusion.py:84-100)
   84|     def __enter__(self):
   85|         orig = _pc.get_prod_section
   86|         w, t = self.weight, self.threshold
   87| 
   88|         def patched(name, *args, **kwargs):
   89|             sec = orig(name, *args, **kwargs)
   90|             if name == "fusion_engine":
   91|                 sec = copy.deepcopy(sec)
   92|                 sec["weight_feature_cluster_similarity"] = w
   93|             elif name == "engine_runner":
   94|                 sec = copy.deepcopy(sec)
   95|                 sec["feature_cluster_similarity_cluster_threshold"] = t
   96|             return sec
   97| 
   98|         self._orig = orig
   99|         _pc.get_prod_section = patched
  100|         return self

### scripts.research.ablate_zone_thr_xauusd_fusion:main  (scripts/research/ablate_zone_thr_xauusd_fusion.py:121-343)
  121| def main(argv=None) -> int:
  122|     ap = argparse.ArgumentParser(description=__doc__)
  123|     ap.add_argument(
  124|         "--thresholds",
  125|         nargs="*",
  126|         type=float,
  127|         default=DEFAULT_THRESHOLDS,
  128|         help="feature_cluster_similarity_cluster_threshold values to ablate",
  129|     )
  130|     ap.add_argument(
  131|         "--out",
  132|         default="results/research/zone_thr_ablation_xauusd_fusion",
  133|     )
  134|     ap.add_argument("--no-selfcheck", action="store_true")
  135|     ap.add_argument("--no-m4", action="store_true", help="skip M4 on changed cells")
  136|     args = ap.parse_args(argv)
  137| 
  138|     if not (Path("data") / f"{INSTRUMENT}_M15.csv").exists():
  139|         raise SystemExit(f"missing data/{INSTRUMENT}_M15.csv")
  140| 
  141|     logging.getLogger("CRT").setLevel(logging.ERROR)
  142|     logging.getLogger("ENGINE_RUNNER").setLevel(logging.ERROR)
  143|     logging.getLogger("ZONE_GATE").setLevel(logging.ERROR)
  144|     logging.getLogger("FEATURE_PIPELINE").setLevel(logging.ERROR)
  145| 
  146|     spine_block = json.loads(Path(SPINE_CONFIG).read_text(encoding="utf-8")).get("spine", {})
  147|     version = spine_block.get("prod_version") or qz._bt.PROD_VERSION
  148| 
  149|     out_dir = Path(args.out)
  150|     out_dir.mkdir(parents=True, exist_ok=True)
  151|     spine_root = out_dir / "_spine"
  152| 
  153|     safe_print("=== XAUUSD full-fusion ZoneGate thr ablation ===")
  154|     safe_print(f"BACKTEST_ENGINE_GATE={os.environ.get('BACKTEST_ENGINE_GATE')}")
  155|     safe_print(f"prod_version={version}")
  156|     safe_print(f"weight_feature_cluster_similarity fixed={DEF_WEIGHT}")
  157|     safe_print(f"thresholds={args.thresholds}")
  158| 
  159|     selfcheck = None
  160|     if not args.no_selfcheck:
  161|         safe_print("\nself-check (injection neutral at thr=0.25)…")
  162|         selfcheck = _selfcheck(version, spine_root)
  163|         safe_print(
  164|             f"  byte_identical={selfcheck['byte_identical']} "
  165|             f"sha={ (selfcheck['unpatched_sha'] or '')[:12] }"
  166|         )
  167|         if not selfcheck["byte_identical"]:
  168|             raise SystemExit(
  169|                 "self-check FAILED — get_prod_section wrap not neutral at defaults. STOP."
  170|             )
  171| 
  172|     # Ensure baseline thr is first
  173|     thresholds = list(args.thresholds)
  174|     if DEF_THRESH not in thresholds:
  175|         thresholds = [DEF_THRESH] + thresholds
  176|     # de-dupe preserve order
  177|     seen = set()
  178|     thr_list = []
  179|     for t in thresholds:
  180|         if t not in seen:
  181|             thr_list.append(float(t))
  182|             seen.add(t)
  183| 
  184|     baseline_sha = ""
  185|     baseline_l1: dict = {}
  186|     cells: dict = {}
  187|     any_change = False
  188| 
  189|     for thr in thr_list:
  190|         cid = f"thr_{str(thr).replace('.', 'p')}"
  191|         is_baseline = abs(thr - DEF_THRESH) < 1e-12
  192|         safe_print(f"\n[cell {cid}] feature_cluster_similarity_cluster_threshold={thr} weight={DEF_WEIGHT}")
  193|         with _InjectZoneThr(DEF_WEIGHT, thr):
  194|             try:
  195|                 l1, entries, sha = qz._run_spine_once(
  196|                     INSTRUMENT, version, spine_root / cid / INSTRUMENT
  197|                 )
  198|             except Exception as e:  # noqa: BLE001
  199|                 safe_print(f"  ERROR: {e}")
  200|                 cells[cid] = {
  201|                     "threshold": thr,
  202|                     "weight_feature_cluster_similarity": DEF_WEIGHT,
  203|                     "error": str(e),
  204|                 }
  205|                 continue
  206| 
  207|         if is_baseline:
  208|             baseline_sha = sha
  209|             baseline_l1 = dict(l1)
  210| 
  211|         changed = (not is_baseline) and bool(baseline_sha) and sha != baseline_sha
  212|         any_change = any_change or changed
  213|         flag = "  CHANGED" if changed else ("  BASELINE" if is_baseline else "  identical")
  214|         safe_print(
  215|             f"  trades={l1.get('approved_trades')} E_r={l1.get('expectancy_r', 0):+.4f} "
  216|             f"tpm={l1.get('trades_per_month')} WR={l1.get('win_rate')} "
  217|             f"entries={len(entries)} sha={(sha or '')[:12]}{flag}"
  218|         )
  219| 
  220|         m4 = {}
  221|         if changed and not args.no_m4:
  222|             try:
  223|                 m4 = qz._m4_for_cell({INSTRUMENT: entries}, [INSTRUMENT])
  224|                 safe_print(f"  M4: { {k: v.get('verdict') for k, v in m4.items()} }")
  225|             except Exception as e:  # noqa: BLE001
  226|                 m4 = {"error": str(e)}
  227|                 safe_print(f"  M4 ERROR: {e}")
  228| 
  229|         delta_e = None
  230|         if baseline_l1 and "expectancy_r" in l1 and "expectancy_r" in baseline_l1:
  231|             delta_e = round(
  232|                 float(l1["expectancy_r"]) - float(baseline_l1["expectancy_r"]), 6
  233|             )
  234| 
  235|         cells[cid] = {
  236|             "threshold": thr,
  237|             "weight_feature_cluster_similarity": DEF_WEIGHT,
  238|             "is_baseline": is_baseline,
  239|             "layer1_g001": l1,
  240|             "entry_count": len(entries),
  241|             "trades_sha": sha,
  242|             "entries_changed_vs_baseline": changed,
  243|             "delta_expectancy_r_vs_baseline": delta_e,
  244|             "delta_trades_vs_baseline": (
  245|                 int(l1.get("approved_trades", 0))
  246|                 - int(baseline_l1.get("approved_trades", 0))
  247|                 if baseline_l1
  248|                 else None
  249|             ),
  250|             "layer2_m4_on_change": m4,
  251|         }
  252| 
  253|     if not any_change:
  254|         verdict = (
  255|             "ZONE_THR_NON_PIVOTAL_ON_XAUUSD_FUSION — entry set byte-identical across all "
  256|             f"tested feature_cluster_similarity_cluster_threshold values (gate-ON, weight={DEF_WEIGHT}); thr lever "
  257|             "does not flip live decisions on this corpus."
  258|         )
  259|     else:
  260|         changed_cells = [
  261|             k for k, v in cells.items() if v.get("entries_changed_vs_baseline")
  262|         ]
  263|         verdict = (
  264|             "ENTRY_SET_CHANGED — at least one thr moved the XAUUSD fusion entry set: "
  265|             + ", ".join(changed_cells)
  266|         )
  267| 
  268|     rc = ResearchConfig.from_file(SPINE_CONFIG)
  269|     body = {
  270|         "experiment": "zone_thr_ablation_xauusd_full_fusion",
  271|         "instrument": INSTRUMENT,
  272|         "mode": "full_fusion_gate_on",
  273|         "backtest_engine_gate": os.environ.get("BACKTEST_ENGINE_GATE"),
  274|         "baseline": {
  275|             "weight_feature_cluster_similarity": DEF_WEIGHT,
  276|             "feature_cluster_similarity_cluster_threshold": DEF_THRESH,
  277|         },
  278|         "thresholds": thr_list,
  279|         "prod_version": version,
  280|         "qualification_version": QUALIFICATION_VERSION,
  281|         "permutation_method_version": PERMUTATION_METHOD_VERSION,
  282|         "bh_method_version": BH_METHOD_VERSION,
  283|         "spine_config_sha256": rc.sha256(),
  284|         **provenance_block(rc.exit_model, rc.round_trip_bps, tie_break=TIE_BREAK_PRODUCTION),
  285|         "selfcheck": selfcheck,
  286|         "any_entry_change": any_change,
  287|         "verdict": verdict,
  288|         "cells": cells,
  289|         "authority": (
  290|             "research observation only — no promote, no config edit; "
  291|             "tunability ≠ authority (CLAUDE.md §6.5)"
  292|         ),
  293|         "prior_context": {
  294|             "scores_jsonl_thr_sweep": "results/analysis/zone_gate_xauusd_trace/threshold_sweep.json",
  295|             "note": (
  296|                 "Standalone ZoneGate scores on XAUUSD were 100% pass at thr<=0.40; "
  297|                 "this ablation tests whether thr still moves the FULL fusion entry set "
  298|                 "(CRT proposes; fusion+decision consume zone pass/fail + score)."
  299|             ),
  300|         },
  301|     }
  302|     body_sha = hashlib.sha256(json.dumps(body, sort_keys=True, indent=2).encode("utf-8")).hexdigest()
  303|     write_report(
  304|         out_dir, "zone_thr_ablation_xauusd_fusion", body,
  305|         extra_manifest={
  306|             "spine_config_sha256": rc.sha256(),
  307|             "instrument": INSTRUMENT,
  308|             "any_entry_change": any_change,
  309|             "verdict": verdict,
  310|         },
  311|     )
  312| 
  313|     # Compact table for console
  314|     safe_print("\n=== SUMMARY TABLE ===")
  315|     safe_print(
  316|         f"{'thr':>6} {'trades':>7} {'entries':>8} {'E_r':>9} "
  317|         f"{'dE':>9} {'dN':>5} {'vs base':>10}"
  318|     )
  319|     for thr in thr_list:
  320|         cid = f"thr_{str(thr).replace('.', 'p')}"
  321|         c = cells.get(cid, {})
  322|         if "error" in c:
  323|             safe_print(f"{thr:6.2f} ERROR {c['error'][:60]}")
  324|             continue
  325|         l1 = c.get("layer1_g001") or {}
  326|         tag = (
  327|             "BASELINE"
  328|             if c.get("is_baseline")
  329|             else ("CHANGED" if c.get("entries_changed_vs_baseline") else "identical")
  330|         )
  331|         dE = c.get("delta_expectancy_r_vs_baseline")
  332|         dN = c.get("delta_trades_vs_baseline")
  333|         dE_s = f"{dE:+.4f}" if dE is not None else "n/a"
  334|         dN_s = f"{dN:+d}" if dN is not None else "n/a"
  335|         safe_print(
  336|             f"{thr:6.2f} {l1.get('approved_trades', 0):7d} {c.get('entry_count', 0):8d} "
  337|             f"{float(l1.get('expectancy_r') or 0):+9.4f} {dE_s:>9} {dN_s:>5} {tag:>10}"
  338|         )
  339| 
  340|     safe_print(f"\nVERDICT: {verdict}")
  341|     safe_print(f"body_sha256={body_sha}")
  342|     safe_print(f"-> {out_dir / 'zone_thr_ablation_xauusd_fusion.json'}")
  343|     return 0

### scripts.research.ablate_zone_thr_xauusd_fusion:_selfcheck  (scripts/research/ablate_zone_thr_xauusd_fusion.py:107-118)
  107| def _selfcheck(version: str, root: Path) -> dict:
  108|     # Unpatched (gate already ON via env)
  109|     _, _, sha_un = qz._run_spine_once(INSTRUMENT, version, root / "_selfcheck_unpatched")
  110|     with _InjectZoneThr(DEF_WEIGHT, DEF_THRESH):
  111|         _, _, sha_pa = qz._run_spine_once(INSTRUMENT, version, root / "_selfcheck_patched")
  112|     return {
  113|         "instrument": INSTRUMENT,
  114|         "unpatched_sha": sha_un,
  115|         "patched_default_sha": sha_pa,
  116|         "byte_identical": bool(sha_un) and sha_un == sha_pa,
  117|         "backtest_engine_gate": os.environ.get("BACKTEST_ENGINE_GATE"),
  118|     }
STUBS (callees outside this flow - signature + first docstring line only)
- utils.console_safe:safe_print  src/utils/console_safe.py:22  `def safe_print(*args: object, sep: str = " ", end: str = "\n", file: TextIO | None = None, flush: bool = False) -> None:`  - Print with graceful Unicode fallback for non-UTF console encodings.
- research.provenance:provenance_block  src/research/provenance.py:232  `def provenance_block(`  - Realism + cost-model + production-truth provenance (M4 adds qual/method versions).
- research.provenance:write_report  src/research/provenance.py:190  `def write_report(`  - Write `body` -> `{stem}.json` (deterministic, sort_keys, indent=2 — no wall-clock, safe
TRIVIAL (omitted, <= 4 lines): _InjectZoneThr.__exit__, _InjectZoneThr.__init__

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
?.from_file[3], ?.sha256[2]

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


============================== PACKET D-0375 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0375 (tier D) - root scripts.research.accepted_trade_attribution:run
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.research] (authority: CLAUDE.md 6.5 (Authority Ladder), MEASUREMENT_CONTRACT.md; F-019, F-022, F-025, F-035, F-082, F-083, F-119, F-120)
  - Research authority only: a script result is information, never fusion/production authority (CLAUDE.md 6.5 Authority Ladder).
  - Corpora are read through the Corpus SSOT (corpus_store.load -> AdmittedCorpus); corpus identity is derived from the bytes consumed, not asserted as a hard-coded hash (F-119). Timestamps are canonical UTC; a configured clock identity is required, never inferred (F-120).
  - Outcomes are derived through forward_walk / multi_tp_walk under the governing exit (intrabar_fixed), not read from opportunities.jsonl, which is a DETECTION stream (F-022, F-088).
  - Cost basis is per asset class: the 12bps flat default is the crypto/FX research standard; XAUUSD/METALS uses the measured component cost model (SEM-015) and adverse stop fill (SEM-016) behind default-off gates (F-082). A wrapper must pass the cost basis its contract declares.
  - A sealed measurement contract (MC-*) declares splits, controls and evidence artifacts; a driver that does not execute a declared control/OOS split is a silent gap (F-083).
  - XAUUSD-only probes read data/mt5/XAUUSD_M15.csv; crypto majors are BNB/ETH/BTC/SOL; units: _pct vs fraction and close-relative atr vs price-unit atr*close (FM-074) must not be mixed (F-072, F-111).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): run -> load_accepted -> write_md
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.accepted_trade_attribution:run  (scripts/research/accepted_trade_attribution.py:89-166)
   89| def run():
   90|     X, rr, win, ts, inst, missing = load_accepted()
   91|     N = X.shape[0]
   92|     insts, counts = np.unique(inst, return_counts=True)
   93|     by_inst = dict(sorted(zip(insts.tolist(), counts.tolist()), key=lambda kv: -kv[1]))
   94|     print(f"[data] N={N}  win_rate={win.mean():.3f}  mean_rr={rr.mean():+.3f}  instruments={by_inst}")
   95| 
   96|     sp = eas.spearman_vec(X, rr)
   97|     mi_rr = mutual_info_regression(np.nan_to_num(X), rr, random_state=SEED)
   98|     mi_win = mutual_info_classif(np.nan_to_num(X), win, random_state=SEED)
   99| 
  100|     # temporal split by opened_at
  101|     order = np.argsort(ts, kind="stable")
  102|     split = int(0.7 * N)
  103|     tr, te = order[:split], order[split:]
  104|     full_r2, mreg = eas.fit_score(X[tr], rr[tr], X[te], rr[te], "reg")
  105|     full_auc, mclf = eas.fit_score(X[tr], win[tr], X[te], win[te], "clf")
  106|     print(f"[model] ACCEPTED full R2(rr)={full_r2:.4f}  AUC(win)={full_auc:.4f}  (baseline opp: R2=0.0042 AUC=0.5149)")
  107|     perm = permutation_importance(mreg, X[te], rr[te], n_repeats=8, random_state=SEED, scoring="r2")
  108|     perm_imp = np.clip(perm.importances_mean, 0, None)
  109| 
  110|     # drop-column marginal
  111|     marg = np.zeros(NF)
  112|     keep = np.arange(NF)
  113|     for j in range(NF):
  114|         cols = keep[keep != j]
  115|         r2j, _ = eas.fit_score(X[np.ix_(tr, cols)], rr[tr], X[np.ix_(te, cols)], rr[te], "reg")
  116|         marg[j] = max(0.0, full_r2 - r2j)
  117| 
  118|     contrib = [eas.decile_contrib(X[:, j], rr) for j in range(NF)]
  119|     act = np.array([eas.activation_rate(X[:, j]) for j in range(NF)])
  120| 
  121|     # temporal stability (sign agreement of spearman on halves)
  122|     sp_tr, sp_te = eas.spearman_vec(X[tr], rr[tr]), eas.spearman_vec(X[te], rr[te])
  123|     denom = sp_tr + sp_te
  124|     temporal = np.clip(np.where(denom > 1e-9, 1 - np.abs(sp_tr - sp_te)/np.where(denom > 1e-9, denom, 1), 0), 0, 1)
  125| 
  126|     # cross-instrument stability (rank consistency across instruments with N>=40)
  127|     big = [i for i, c in by_inst.items() if c >= 40]
  128|     if len(big) >= 2:
  129|         ranks = []
  130|         for i in big:
  131|             m = inst == i
  132|             v = eas.spearman_vec(X[m], rr[m])
  133|             ranks.append(np.argsort(np.argsort(-v)))
  134|         ranks = np.vstack(ranks)
  135|         xinst = 1 - (ranks.max(0) - ranks.min(0)) / (NF - 1)
  136|     else:
  137|         xinst = np.full(NF, 0.5)
  138| 
  139|     def norm(v):
  140|         v = np.clip(v, 0, None); m = v.max(); return v/m if m > 0 else v
  141|     imp_n = norm(0.5*norm(perm_imp) + 0.3*norm(mi_rr) + 0.2*norm(sp))
  142|     surv = np.clip(temporal, 0, 1) * np.clip(xinst, 0, 1)
  143|     edge = imp_n * surv * norm(marg)
  144|     edge_n = np.array([c["edge_support_n"] for c in contrib])
  145|     robust = (act >= ACT_FLOOR) & (edge_n >= N_FLOOR)
  146| 
  147|     rows = []
  148|     for j, f in enumerate(FEATURES):
  149|         rows.append(dict(feature=f, family=eas._family(f), importance=round(float(imp_n[j]), 4),
  150|                          perm=round(float(perm_imp[j]), 6), mi_rr=round(float(mi_rr[j]), 6),
  151|                          spearman_abs=round(float(sp[j]), 4), marginal_dr2=round(float(marg[j]), 6),
  152|                          pf_spread=round(contrib[j]["pf_spread"], 4), exp_spread=round(contrib[j]["exp_spread"], 4),
  153|                          temporal=round(float(temporal[j]), 4), xinst=round(float(xinst[j]), 4),
  154|                          survivability=round(float(surv[j]), 4), activation=round(float(act[j]), 4),
  155|                          edge_support_n=int(edge_n[j]), edge_score=round(float(edge[j]), 5), robust=bool(robust[j])))
  156|     rows.sort(key=lambda r: r["edge_score"], reverse=True)
  157| 
  158|     meta = dict(generated=datetime.now(timezone.utc).isoformat(), seed=SEED, n_accepted=int(N),
  159|                 win_rate=round(float(win.mean()), 4), mean_rr=round(float(rr.mean()), 4),
  160|                 by_instrument=by_inst, missing_features=missing,
  161|                 accepted_full_r2=round(full_r2, 4), accepted_full_auc=round(full_auc, 4),
  162|                 baseline_opp_r2=0.0042, baseline_opp_auc=0.5149)
  163|     OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
  164|     json.dump(dict(meta=meta, features=rows), open(OUT_JSON, "w", encoding="utf-8"), indent=2)
  165|     write_md(meta, rows)
  166|     print(f"[write] {OUT_MD.relative_to(ROOT)}")

### scripts.research.accepted_trade_attribution:load_accepted  (scripts/research/accepted_trade_attribution.py:35-86)
   35| def load_accepted():
   36|     """Pool all results/**/*_trades.csv → (X, rr, win, ts, inst), filtered + deduped."""
   37|     files = sorted(ROOT.glob("results/**/*_trades.csv"))
   38|     print(f"[load] {len(files)} trade CSVs")
   39|     seen, rows = set(), []
   40|     missing_cols = None
   41|     for fp in files:
   42|         try:
   43|             rdr = list(csv.DictReader(open(fp, encoding="utf-8")))
   44|         except Exception:
   45|             continue
   46|         if not rdr:
   47|             continue
   48|         cols = rdr[0].keys()
   49|         present = [f for f in FEATURES if f in cols]
   50|         if missing_cols is None:
   51|             missing_cols = [f for f in FEATURES if f not in cols]
   52|         if "pnl_rr_net" not in cols or len(present) < 30:
   53|             continue
   54|         inst = (rdr[0].get("instrument") or fp.parts[-3] or "?")
   55|         for r in rdr:
   56|             try:
   57|                 rr = float(r.get("pnl_rr_net") or "nan")
   58|             except ValueError:
   59|                 continue
   60|             if not np.isfinite(rr):
   61|                 continue
   62|             vec = []
   63|             ok = True
   64|             for f in FEATURES:
   65|                 v = r.get(f)
   66|                 try:
   67|                     vec.append(float(v) if v not in (None, "") else 0.0)
   68|                 except ValueError:
   69|                     vec.append(0.0)
   70|             zero_frac = sum(1 for x in vec if x == 0.0) / len(vec)
   71|             if zero_frac > 0.5:               # zero-feature guard (stale lookup) → drop
   72|                 continue
   73|             key = (inst, r.get("opened_at"), r.get("direction"), r.get("entry"), r.get("sl"), r.get("tp"))
   74|             if key in seen:
   75|                 continue
   76|             seen.add(key)
   77|             rows.append((vec, rr, 1 if rr > 0 else 0, str(r.get("opened_at", "")), inst))
   78|     X = np.array([r[0] for r in rows], float)
   79|     rr = np.array([r[1] for r in rows], float)
   80|     win = np.array([r[2] for r in rows], int)
   81|     ts = np.array([r[3] for r in rows], object)
   82|     inst = np.array([r[4] for r in rows], object)
   83|     print(f"[load] unique valid accepted trades = {X.shape[0]:,}  (dropped degenerate/dupes)")
   84|     if missing_cols:
   85|         print(f"[load] features absent from trade CSVs: {missing_cols}")
   86|     return X, rr, win, ts, inst, missing_cols or []

### scripts.research.accepted_trade_attribution:write_md  (scripts/research/accepted_trade_attribution.py:169-221)
  169| def write_md(meta, rows):
  170|     durable = [r for r in rows if r["robust"]]
  171|     auc, r2 = meta["accepted_full_auc"], meta["accepted_full_r2"]
  172|     delta = auc - meta["baseline_opp_auc"]
  173|     # tiered, honest verdict — AUC alone is not enough; require positive generalization (R²>0) for "strong"
  174|     if auc >= 0.60 and r2 > 0 and any(r["marginal_dr2"] > 0.005 for r in rows):
  175|         verdict = ("**Feature edge EMERGES post-selection** — accepted trades are separably predictable by "
  176|                    "features (AUC well above chance *and* positive out-of-sample R²). A filtered predictor "
  177|                    "(Probability Surface on accepted trades) is worth building.")
  178|     elif auc >= 0.55:
  179|         verdict = (f"**Weak / suggestive — INCONCLUSIVE.** Direction-only AUC lifted {meta['baseline_opp_auc']}→{auc} "
  180|                    f"(Δ{delta:+.3f}), so features carry *a little* more signal among accepted trades than among all "
  181|                    f"candles. BUT R²(rr)={r2} is **negative** (magnitude is unpredictable — the model generalizes "
  182|                    f"worse than the mean), the marginal-ΔR² column is computed off that negative-R² model so it is "
  183|                    f"**not reliable**, and N={meta['n_accepted']} across heterogeneous configs is too small to trust. "
  184|                    f"This does **not** justify building a feature/cluster predictor yet — it justifies getting more "
  185|                    f"clean accepted-trade samples (fix feedback-loop Break 2) and looking at Study 2.")
  186|     else:
  187|         verdict = ("**Feature edge does NOT emerge** — even among selected trades, features ≈ chance. The edge is the "
  188|                    "**selection sequence itself** → Study 2; deprioritize feature/cluster intelligence.")
  189|     L = ["# Accepted-Trade Attribution Study (Study 1)\n",
  190|          f"> Point-in-time, {meta['generated']} (seed {meta['seed']}). PURE MEASUREMENT — no production change. "
  191|          f"Pooled CRT-accepted/executed trades from `results/**/*_trades.csv`. N={meta['n_accepted']:,} unique valid "
  192|          f"(win-rate {meta['win_rate']}, mean rr {meta['mean_rr']:+}). By instrument: {meta['by_instrument']}.\n",
  193|          "## Headline — does feature edge EMERGE after selection?\n",
  194|          f"- **Selection already produces positive expectancy:** accepted trades = mean rr **{meta['mean_rr']:+}R** at "
  195|          f"**{meta['win_rate']:.1%}** win-rate (the per-candle opportunity pool is ~0). The edge is demonstrably in the "
  196|          f"selection. The question is whether *features* add anything on top.",
  197|          f"- **Accepted-trade multivariate model:** AUC(win)=**{auc}**, R²(rr)=**{r2}**  "
  198|          f"vs per-candle baseline AUC={meta['baseline_opp_auc']}, R²={meta['baseline_opp_r2']}  "
  199|          f"(ΔAUC = **{delta:+.4f}**).",
  200|          f"- **Verdict:** {verdict}",
  201|          f"- **Recurring (weak) candidates:** the only features with any signal are volatility-context — "
  202|          f"`atr`/`volatility_ratio`/`rsi_14` top importance — consistent with *volatility regime* mattering at entry, "
  203|          f"but marginal is unreliable at this N.",
  204|          f"- **Durable features (coverage-gated):** {len(durable)}/{len(rows)} — NOTE: at N={meta['n_accepted']} the "
  205|          f"decile expectancy spreads are large from noise, so the coverage gate is weakly discriminating here; trust "
  206|          f"the Edge Score / marginal collapse, not the count.\n",
  207|          "## Attribution table (durable tier, by Edge Score)\n",
  208|          "| Feature | Family | Importance | Marginal(ΔR²) | PF-spread | Exp-spread | Temporal | X-Inst | act% / edgeN | Edge Score |",
  209|          "|" + "---|"*11]
  210|     for r in (durable or rows[:8]):
  211|         L.append(f"| {r['feature']} | {r['family']} | {r['importance']:.3f} | {r['marginal_dr2']:.4f} | "
  212|                  f"{r['pf_spread']:.2f} | {r['exp_spread']:.3f} | {r['temporal']:.2f} | {r['xinst']:.2f} | "
  213|                  f"{r['activation']*100:.0f}% / {r['edge_support_n']:,} | **{r['edge_score']:.4f}** |")
  214|     L += ["\n## Caveats\n",
  215|           "- **Config/period heterogeneity (dominant):** the 731 runs span many param configs and date ranges; "
  216|           "pooled attribution mixes regimes. Per-instrument N is small.",
  217|           "- **Survivorship:** only executed trades; no rejected-candidate counterfactual here (that is Study 2).",
  218|           f"- **Missing features in trade CSVs:** {meta['missing_features'] or 'none'} (excluded if absent).",
  219|           "- Low N inflates importance variance; treat single-feature spikes with suspicion. correlation ≠ causation."]
  220|     OUT_MD.parent.mkdir(parents=True, exist_ok=True)
  221|     OUT_MD.write_text("\n".join(L) + "\n", encoding="utf-8")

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


============================== PACKET D-0387 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0387 (tier D) - root scripts.research.build_bar_matrix:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.research] (authority: CLAUDE.md 6.5 (Authority Ladder), MEASUREMENT_CONTRACT.md; F-019, F-022, F-025, F-035, F-082, F-083, F-119, F-120)
  - Research authority only: a script result is information, never fusion/production authority (CLAUDE.md 6.5 Authority Ladder).
  - Corpora are read through the Corpus SSOT (corpus_store.load -> AdmittedCorpus); corpus identity is derived from the bytes consumed, not asserted as a hard-coded hash (F-119). Timestamps are canonical UTC; a configured clock identity is required, never inferred (F-120).
  - Outcomes are derived through forward_walk / multi_tp_walk under the governing exit (intrabar_fixed), not read from opportunities.jsonl, which is a DETECTION stream (F-022, F-088).
  - Cost basis is per asset class: the 12bps flat default is the crypto/FX research standard; XAUUSD/METALS uses the measured component cost model (SEM-015) and adverse stop fill (SEM-016) behind default-off gates (F-082). A wrapper must pass the cost basis its contract declares.
  - A sealed measurement contract (MC-*) declares splits, controls and evidence artifacts; a driver that does not execute a declared control/OOS split is a silent gap (F-083).
  - XAUUSD-only probes read data/mt5/XAUUSD_M15.csv; crypto majors are BNB/ETH/BTC/SOL; units: _pct vs fraction and close-relative atr vs price-unit atr*close (FM-074) must not be mixed (F-072, F-111).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): _code_identity
- Called from: scripts.research.build_bar_matrix:build_bar_matrix
KNOWN (already recorded - do NOT re-report these):
- F-064: The FM-022/023 dimensional-mix decision-surface defect (F-061) generalizes from crypto to XAUUSD — measured, not activated
- F-086: The declared feature and state vocabulary does not mark a profitable entry bar on XAUUSD M15 — outcome-first inversion finds real conditiona

CODE (only these functions are under review; STUBS are context only)
### scripts.research.build_bar_matrix:_code_identity  (scripts/research/build_bar_matrix.py:298-311)
  298| def _code_identity() -> dict:
  299|     """HEAD sha + whether tracked files differ from it. `None` = git unavailable, not clean."""
  300|     def _run(*args: str):
  301|         try:
  302|             out = subprocess.run(
  303|                 ["git", *args], cwd=_ROOT, capture_output=True, text=True, timeout=60
  304|             )
  305|         except Exception:  # noqa: BLE001 — provenance is best-effort, never blocks a build
  306|             return None
  307|         return out.stdout.strip() if out.returncode == 0 else None
  308| 
  309|     sha = _run("rev-parse", "HEAD")
  310|     status = _run("status", "--porcelain", "--untracked-files=no")
  311|     return {"git_sha": sha, "tree_dirty": None if status is None else bool(status)}

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
_run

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


============================== PACKET D-0389 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0389 (tier D) - root scripts.research.build_boundary_hypothesis_eval:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.research] (authority: CLAUDE.md 6.5 (Authority Ladder), MEASUREMENT_CONTRACT.md; F-019, F-022, F-025, F-035, F-082, F-083, F-119, F-120)
  - Research authority only: a script result is information, never fusion/production authority (CLAUDE.md 6.5 Authority Ladder).
  - Corpora are read through the Corpus SSOT (corpus_store.load -> AdmittedCorpus); corpus identity is derived from the bytes consumed, not asserted as a hard-coded hash (F-119). Timestamps are canonical UTC; a configured clock identity is required, never inferred (F-120).
  - Outcomes are derived through forward_walk / multi_tp_walk under the governing exit (intrabar_fixed), not read from opportunities.jsonl, which is a DETECTION stream (F-022, F-088).
  - Cost basis is per asset class: the 12bps flat default is the crypto/FX research standard; XAUUSD/METALS uses the measured component cost model (SEM-015) and adverse stop fill (SEM-016) behind default-off gates (F-082). A wrapper must pass the cost basis its contract declares.
  - A sealed measurement contract (MC-*) declares splits, controls and evidence artifacts; a driver that does not execute a declared control/OOS split is a silent gap (F-083).
  - XAUUSD-only probes read data/mt5/XAUUSD_M15.csv; crypto majors are BNB/ETH/BTC/SOL; units: _pct vs fraction and close-relative atr vs price-unit atr*close (FM-074) must not be mixed (F-072, F-111).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.build_boundary_hypothesis_eval:main  (scripts/research/build_boundary_hypothesis_eval.py:14-59)
   14| def main() -> int:
   15|     ap = argparse.ArgumentParser()
   16|     ap.add_argument("--csv", default="data/mt5/XAUUSD_M15.csv")
   17|     ap.add_argument("--instrument", default="XAUUSD")
   18|     ap.add_argument("--out-dir", default="results/zone_maps")
   19|     ap.add_argument("--stem", default="xauusd_phase1_boundary_hypothesis")
   20|     ap.add_argument("--no-guard-xauusd", action="store_true")
   21|     args = ap.parse_args()
   22| 
   23|     csv_path = args.csv
   24|     if not args.no_guard_xauusd and args.instrument.upper() == "XAUUSD":
   25|         from data_ingestion.xauusd_phase1_candidate import guard_xauusd_csv_path
   26| 
   27|         csv_path = str(guard_xauusd_csv_path(csv_path, "XAUUSD"))
   28| 
   29|     from research.zone_mapping.boundary_hypothesis_eval import (
   30|         boundary_eval_to_markdown,
   31|         run_from_csv,
   32|     )
   33| 
   34|     print(f"Boundary hypothesis eval on {csv_path} …", flush=True)
   35|     ev = run_from_csv(csv_path, instrument=args.instrument)
   36|     out = Path(args.out_dir)
   37|     out.mkdir(parents=True, exist_ok=True)
   38|     jp = out / f"{args.stem}.json"
   39|     mp = out / f"{args.stem}.md"
   40|     jp.write_text(json.dumps(ev, indent=2), encoding="utf-8")
   41|     mp.write_text(
   42|         boundary_eval_to_markdown(
   43|             ev, title=f"Boundary hypothesis — {args.instrument}"
   44|         ),
   45|         encoding="utf-8",
   46|     )
   47|     print(f"wrote {jp}")
   48|     print(f"wrote {mp}")
   49|     for ctx, pack in (ev.get("by_context") or {}).items():
   50|         if pack.get("insufficient"):
   51|             continue
   52|         hs = pack.get("hypothesis_support") or {}
   53|         print(
   54|             f"{ctx}: Δmargin(DISP-other)={pack.get('delta_margin_disp_minus_other')} "
   55|             f"Δscore={pack.get('delta_score_disp_minus_other')} "
   56|             f"boundary_ok={hs.get('boundary_hyp_supported_for_state')} "
   57|             f"score_inv={hs.get('score_inverted_for_state')}"
   58|         )
   59|     return 0
STUBS (callees outside this flow - signature + first docstring line only)
- data_ingestion.xauusd_phase1_candidate:guard_xauusd_csv_path  src/data_ingestion/xauusd_phase1_candidate.py:246  `def guard_xauusd_csv_path(`  - For XAUUSD M15 loads: rewrite to frozen candidate + verify hash/range.
- research.zone_mapping.boundary_hypothesis_eval:run_from_csv  src/research/zone_mapping/boundary_hypothesis_eval.py:525  `def run_from_csv(csv_path: str, *, instrument: str = "XAUUSD") -> dict[str, Any]:`
- research.zone_mapping.boundary_hypothesis_eval:boundary_eval_to_markdown  src/research/zone_mapping/boundary_hypothesis_eval.py:401  `def boundary_eval_to_markdown(ev: Mapping[str, Any], *, title: str = "") -> str:`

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


============================== PACKET D-0392 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0392 (tier D) - root scripts.research.build_displacement_zone_event_study:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.research] (authority: CLAUDE.md 6.5 (Authority Ladder), MEASUREMENT_CONTRACT.md; F-019, F-022, F-025, F-035, F-082, F-083, F-119, F-120)
  - Research authority only: a script result is information, never fusion/production authority (CLAUDE.md 6.5 Authority Ladder).
  - Corpora are read through the Corpus SSOT (corpus_store.load -> AdmittedCorpus); corpus identity is derived from the bytes consumed, not asserted as a hard-coded hash (F-119). Timestamps are canonical UTC; a configured clock identity is required, never inferred (F-120).
  - Outcomes are derived through forward_walk / multi_tp_walk under the governing exit (intrabar_fixed), not read from opportunities.jsonl, which is a DETECTION stream (F-022, F-088).
  - Cost basis is per asset class: the 12bps flat default is the crypto/FX research standard; XAUUSD/METALS uses the measured component cost model (SEM-015) and adverse stop fill (SEM-016) behind default-off gates (F-082). A wrapper must pass the cost basis its contract declares.
  - A sealed measurement contract (MC-*) declares splits, controls and evidence artifacts; a driver that does not execute a declared control/OOS split is a silent gap (F-083).
  - XAUUSD-only probes read data/mt5/XAUUSD_M15.csv; crypto majors are BNB/ETH/BTC/SOL; units: _pct vs fraction and close-relative atr vs price-unit atr*close (FM-074) must not be mixed (F-072, F-111).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.build_displacement_zone_event_study:main  (scripts/research/build_displacement_zone_event_study.py:14-61)
   14| def main() -> int:
   15|     ap = argparse.ArgumentParser()
   16|     ap.add_argument("--csv", default="data/mt5/XAUUSD_M15.csv")
   17|     ap.add_argument("--instrument", default="XAUUSD")
   18|     ap.add_argument("--half-window", type=int, default=10)
   19|     ap.add_argument("--out-dir", default="results/zone_maps")
   20|     ap.add_argument("--stem", default="xauusd_phase1_displacement_zone_event_study")
   21|     ap.add_argument("--no-guard-xauusd", action="store_true")
   22|     args = ap.parse_args()
   23| 
   24|     csv_path = args.csv
   25|     if not args.no_guard_xauusd and args.instrument.upper() == "XAUUSD":
   26|         from data_ingestion.xauusd_phase1_candidate import guard_xauusd_csv_path
   27| 
   28|         csv_path = str(guard_xauusd_csv_path(csv_path, "XAUUSD"))
   29| 
   30|     from research.zone_mapping.displacement_zone_event_study import (
   31|         event_study_to_markdown,
   32|         run_study_from_csv,
   33|     )
   34| 
   35|     print(f"Running DISPLACEMENT×zone event study on {csv_path} …", flush=True)
   36|     es, _labels = run_study_from_csv(
   37|         csv_path, instrument=args.instrument, half_window=args.half_window
   38|     )
   39|     out = Path(args.out_dir)
   40|     out.mkdir(parents=True, exist_ok=True)
   41|     jp = out / f"{args.stem}.json"
   42|     mp = out / f"{args.stem}.md"
   43|     # Drop bulky first_entry_lags lists from MD-facing copy? keep full in JSON
   44|     jp.write_text(json.dumps(es, indent=2), encoding="utf-8")
   45|     mp.write_text(
   46|         event_study_to_markdown(
   47|             es,
   48|             title=f"DISPLACEMENT lead/lag × rare zones — {args.instrument}",
   49|         ),
   50|         encoding="utf-8",
   51|     )
   52|     print(f"n_displacement_starts={es['n_displacement_starts']}")
   53|     print(f"baseline_rare_rate={es['baseline_rare_zone_rate']:.4f}")
   54|     any_r = es["rare_entry_timing"]["any_rare"]
   55|     print(
   56|         f"any_rare first-entry: n={any_r.get('n')} mean_lag={any_r.get('mean_lag')} "
   57|         f"P(before)={any_r.get('frac_before')} P(0)={any_r.get('frac_at_0')} P(after)={any_r.get('frac_after')}"
   58|     )
   59|     print(f"wrote {jp}")
   60|     print(f"wrote {mp}")
   61|     return 0
STUBS (callees outside this flow - signature + first docstring line only)
- data_ingestion.xauusd_phase1_candidate:guard_xauusd_csv_path  src/data_ingestion/xauusd_phase1_candidate.py:246  `def guard_xauusd_csv_path(`  - For XAUUSD M15 loads: rewrite to frozen candidate + verify hash/range.
- research.zone_mapping.displacement_zone_event_study:run_study_from_csv  src/research/zone_mapping/displacement_zone_event_study.py:304  `def run_study_from_csv(`
- research.zone_mapping.displacement_zone_event_study:event_study_to_markdown  src/research/zone_mapping/displacement_zone_event_study.py:214  `def event_study_to_markdown(es: Mapping[str, Any], *, title: str = "") -> str:`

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


============================== PACKET D-0394 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0394 (tier D) - root scripts.research.build_gaussian_delta_gap_eval:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.research] (authority: CLAUDE.md 6.5 (Authority Ladder), MEASUREMENT_CONTRACT.md; F-019, F-022, F-025, F-035, F-082, F-083, F-119, F-120)
  - Research authority only: a script result is information, never fusion/production authority (CLAUDE.md 6.5 Authority Ladder).
  - Corpora are read through the Corpus SSOT (corpus_store.load -> AdmittedCorpus); corpus identity is derived from the bytes consumed, not asserted as a hard-coded hash (F-119). Timestamps are canonical UTC; a configured clock identity is required, never inferred (F-120).
  - Outcomes are derived through forward_walk / multi_tp_walk under the governing exit (intrabar_fixed), not read from opportunities.jsonl, which is a DETECTION stream (F-022, F-088).
  - Cost basis is per asset class: the 12bps flat default is the crypto/FX research standard; XAUUSD/METALS uses the measured component cost model (SEM-015) and adverse stop fill (SEM-016) behind default-off gates (F-082). A wrapper must pass the cost basis its contract declares.
  - A sealed measurement contract (MC-*) declares splits, controls and evidence artifacts; a driver that does not execute a declared control/OOS split is a silent gap (F-083).
  - XAUUSD-only probes read data/mt5/XAUUSD_M15.csv; crypto majors are BNB/ETH/BTC/SOL; units: _pct vs fraction and close-relative atr vs price-unit atr*close (FM-074) must not be mixed (F-072, F-111).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _default_csv -> _run_one
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.build_gaussian_delta_gap_eval:main  (scripts/research/build_gaussian_delta_gap_eval.py:81-129)
   81| def main() -> int:
   82|     ap = argparse.ArgumentParser(
   83|         description="H-GAUSS-DELTA-001 calibration gap study (research only)"
   84|     )
   85|     ap.add_argument("--instrument", default="BNBUSDT")
   86|     ap.add_argument("--csv", default="")
   87|     ap.add_argument("--all-majors", action="store_true")
   88|     ap.add_argument("--out-dir", default="results/zone_maps")
   89|     ap.add_argument("--max-bars", type=int, default=0)
   90|     ap.add_argument("--progress-every", type=int, default=10000)
   91|     args = ap.parse_args()
   92| 
   93|     out = Path(args.out_dir)
   94|     instruments = list(MAJORS) if args.all_majors else [args.instrument.upper()]
   95|     results = []
   96|     for inst in instruments:
   97|         csv_path = args.csv if (args.csv and not args.all_majors) else _default_csv(inst)
   98|         results.append(
   99|             _run_one(
  100|                 inst,
  101|                 csv_path,
  102|                 out,
  103|                 max_bars=max(0, int(args.max_bars)),
  104|                 progress_every=max(0, int(args.progress_every)),
  105|             )
  106|         )
  107| 
  108|     if args.all_majors:
  109|         pooled = {
  110|             "program": "H-GAUSS-DELTA-001",
  111|             "schema_version": "h_gauss_delta_001_pooled_v1",
  112|             "authority": "research_only",
  113|             "instruments": instruments,
  114|             "per_instrument_verdicts": {
  115|                 r.get("instrument"): (r.get("gate") or {}).get("program_verdict")
  116|                 if not r.get("skipped")
  117|                 else f"SKIP:{r.get('skip_reason')}"
  118|                 for r in results
  119|             },
  120|             "notes": [
  121|                 "Pooled rollup is navigational only; primary claims stay per-instrument cells.",
  122|                 "Coordinator / fusion wire remain unauthorized.",
  123|             ],
  124|         }
  125|         pj = out / "pooled_h_gauss_delta_001.json"
  126|         pj.write_text(json.dumps(pooled, indent=2), encoding="utf-8")
  127|         print(f"wrote {pj}", flush=True)
  128| 
  129|     return 0

### scripts.research.build_gaussian_delta_gap_eval:_run_one  (scripts/research/build_gaussian_delta_gap_eval.py:31-78)
   31| def _run_one(
   32|     instrument: str,
   33|     csv_path: str,
   34|     out_dir: Path,
   35|     *,
   36|     max_bars: int,
   37|     progress_every: int,
   38| ) -> dict:
   39|     from research.zone_mapping.gaussian_delta_gap_eval import (
   40|         report_to_markdown,
   41|         run_from_csv,
   42|     )
   43| 
   44|     print(f"=== {instrument} H-GAUSS-DELTA-001 on {csv_path} ===", flush=True)
   45|     if not Path(csv_path).exists():
   46|         rep = {
   47|             "program": "H-GAUSS-DELTA-001",
   48|             "instrument": instrument,
   49|             "skipped": True,
   50|             "skip_reason": f"csv_missing:{csv_path}",
   51|         }
   52|     else:
   53|         rep = run_from_csv(
   54|             csv_path,
   55|             instrument=instrument,
   56|             max_bars=max_bars,
   57|             progress_every=progress_every,
   58|         )
   59|     stem = f"{instrument.lower()}_h_gauss_delta_001"
   60|     out_dir.mkdir(parents=True, exist_ok=True)
   61|     jp = out_dir / f"{stem}.json"
   62|     mp = out_dir / f"{stem}.md"
   63|     jp.write_text(json.dumps(rep, indent=2), encoding="utf-8")
   64|     mp.write_text(report_to_markdown(rep), encoding="utf-8")
   65|     print(f"wrote {jp}", flush=True)
   66|     print(f"wrote {mp}", flush=True)
   67|     if rep.get("skipped"):
   68|         print(f"  SKIP: {rep.get('skip_reason')}", flush=True)
   69|     else:
   70|         gate = rep.get("gate") or {}
   71|         print(f"  verdict={gate.get('program_verdict')}", flush=True)
   72|         for s in rep.get("strata") or []:
   73|             if s.get("primary"):
   74|                 print(
   75|                     f"  {s.get('stratum')}: claim={s.get('claim')} n_oos={s.get('n_oos')}",
   76|                     flush=True,
   77|                 )
   78|     return rep
STUBS (callees outside this flow - signature + first docstring line only)
- research.zone_mapping.gaussian_delta_gap_eval:run_from_csv  src/research/zone_mapping/gaussian_delta_gap_eval.py:629  `def run_from_csv(`
- research.zone_mapping.gaussian_delta_gap_eval:report_to_markdown  src/research/zone_mapping/gaussian_delta_gap_eval.py:648  `def report_to_markdown(rep: Mapping[str, Any], *, title: str = "") -> str:`
TRIVIAL (omitted, <= 4 lines): _default_csv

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


============================== PACKET D-0395 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0395 (tier D) - root scripts.research.build_gaussian_family_shadow_eval:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.research] (authority: CLAUDE.md 6.5 (Authority Ladder), MEASUREMENT_CONTRACT.md; F-019, F-022, F-025, F-035, F-082, F-083, F-119, F-120)
  - Research authority only: a script result is information, never fusion/production authority (CLAUDE.md 6.5 Authority Ladder).
  - Corpora are read through the Corpus SSOT (corpus_store.load -> AdmittedCorpus); corpus identity is derived from the bytes consumed, not asserted as a hard-coded hash (F-119). Timestamps are canonical UTC; a configured clock identity is required, never inferred (F-120).
  - Outcomes are derived through forward_walk / multi_tp_walk under the governing exit (intrabar_fixed), not read from opportunities.jsonl, which is a DETECTION stream (F-022, F-088).
  - Cost basis is per asset class: the 12bps flat default is the crypto/FX research standard; XAUUSD/METALS uses the measured component cost model (SEM-015) and adverse stop fill (SEM-016) behind default-off gates (F-082). A wrapper must pass the cost basis its contract declares.
  - A sealed measurement contract (MC-*) declares splits, controls and evidence artifacts; a driver that does not execute a declared control/OOS split is a silent gap (F-083).
  - XAUUSD-only probes read data/mt5/XAUUSD_M15.csv; crypto majors are BNB/ETH/BTC/SOL; units: _pct vs fraction and close-relative atr vs price-unit atr*close (FM-074) must not be mixed (F-072, F-111).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main -> _default_csv
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.build_gaussian_family_shadow_eval:main  (scripts/research/build_gaussian_family_shadow_eval.py:32-130)
   32| def main() -> int:
   33|     ap = argparse.ArgumentParser(
   34|         description="Gaussian H/ML shadow_ml family measurement (research only)"
   35|     )
   36|     ap.add_argument("--instrument", default="BNBUSDT")
   37|     ap.add_argument("--csv", default="")
   38|     ap.add_argument("--out-dir", default="results/zone_maps")
   39|     ap.add_argument("--stem", default="")
   40|     ap.add_argument(
   41|         "--candidate-mode",
   42|         default="sweep_or_rare_entry",
   43|         choices=(
   44|             "sweep_or_rare_entry",
   45|             "sweep",
   46|             "rare_entry",
   47|             "trade_opened",
   48|             "all_directional",
   49|         ),
   50|     )
   51|     ap.add_argument(
   52|         "--econ-stride",
   53|         type=int,
   54|         default=1,
   55|         help="Subsample candidates for forward_walk (1=all)",
   56|     )
   57|     ap.add_argument(
   58|         "--max-bars",
   59|         type=int,
   60|         default=0,
   61|         help="Cap post-warmup bars (0=all; for smoke tests)",
   62|     )
   63|     ap.add_argument("--progress-every", type=int, default=5000)
   64|     args = ap.parse_args()
   65| 
   66|     instrument = args.instrument.upper()
   67|     csv_path = args.csv or _default_csv(instrument)
   68|     if instrument == "XAUUSD":
   69|         from data_ingestion.xauusd_phase1_candidate import guard_xauusd_csv_path
   70| 
   71|         csv_path = str(guard_xauusd_csv_path(csv_path, "XAUUSD"))
   72| 
   73|     csv_p = Path(csv_path)
   74|     if not csv_p.exists():
   75|         print(f"ERROR: csv not found: {csv_path}", file=sys.stderr)
   76|         return 2
   77| 
   78|     from research.zone_mapping.gaussian_family_shadow_eval import (
   79|         report_to_markdown,
   80|         run_from_csv,
   81|     )
   82| 
   83|     stem = args.stem or f"{instrument.lower()}_gaussian_family_shadow"
   84|     print(
   85|         f"Gaussian family shadow_ml eval on {csv_path} ({instrument}) …",
   86|         flush=True,
   87|     )
   88|     rep = run_from_csv(
   89|         str(csv_p),
   90|         instrument=instrument,
   91|         candidate_mode=args.candidate_mode,
   92|         econ_stride=max(1, int(args.econ_stride)),
   93|         max_bars=max(0, int(args.max_bars)),
   94|         progress_every=max(0, int(args.progress_every)),
   95|     )
   96| 
   97|     out = Path(args.out_dir)
   98|     out.mkdir(parents=True, exist_ok=True)
   99|     jp = out / f"{stem}.json"
  100|     mp = out / f"{stem}.md"
  101|     jp.write_text(json.dumps(rep, indent=2), encoding="utf-8")
  102|     mp.write_text(
  103|         report_to_markdown(rep, title=f"Gaussian family shadow — {instrument}"),
  104|         encoding="utf-8",
  105|     )
  106|     print(f"wrote {jp}")
  107|     print(f"wrote {mp}")
  108| 
  109|     o = rep.get("overall") or {}
  110|     print(
  111|         f"OVERALL n={o.get('n')} agree={o.get('agreement_rate')} "
  112|         f"|Δ|={o.get('mean_abs_delta')} ml_fallback={o.get('ml_fallback_rate')}"
  113|     )
  114|     for ctx in ("SWEEP", "RANGE", "RARE_ENTRY", "BOUNDARY", "RARE_ENTRY_SWEEP"):
  115|         p = (rep.get("by_geometry_context") or {}).get(ctx) or {}
  116|         if not p.get("n"):
  117|             continue
  118|         print(
  119|             f"  {ctx:<18} n={p.get('n'):<6} agree={p.get('agreement_rate')} "
  120|             f"|Δ|={p.get('mean_abs_delta')} high={p.get('agree_high_rate')}"
  121|         )
  122|     econ = (rep.get("economic") or {}).get("subsets") or {}
  123|     print("ECONOMIC (candidate base):")
  124|     for name in ("base", "h_pass", "ml_pass", "agree_high", "disagree"):
  125|         s = econ.get(name) or {}
  126|         print(
  127|             f"  {name:<12} n={s.get('n')} E={s.get('expectancy_rr_net')} "
  128|             f"WR={s.get('win_rate')} PF={s.get('profit_factor')}"
  129|         )
  130|     return 0
STUBS (callees outside this flow - signature + first docstring line only)
- data_ingestion.xauusd_phase1_candidate:guard_xauusd_csv_path  src/data_ingestion/xauusd_phase1_candidate.py:246  `def guard_xauusd_csv_path(`  - For XAUUSD M15 loads: rewrite to frozen candidate + verify hash/range.
- research.zone_mapping.gaussian_family_shadow_eval:run_from_csv  src/research/zone_mapping/gaussian_family_shadow_eval.py:873  `def run_from_csv(`
- research.zone_mapping.gaussian_family_shadow_eval:report_to_markdown  src/research/zone_mapping/gaussian_family_shadow_eval.py:900  `def report_to_markdown(rep: Mapping[str, Any], *, title: str = "") -> str:`
TRIVIAL (omitted, <= 4 lines): _default_csv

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


============================== PACKET D-0396 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: D-0396 (tier D) - root scripts.research.build_rare_zone_context_filter_eval:main
- Intended behaviour (spec):
  [scripts] (authority: CLAUDE.md 3.1 step 1, 3.3 (CLI entry point), 1.5, 6.5, 4 (Windows console encoding))
  - A script is a thin argparse wrapper: it imports from src/ and must not carry its own business logic or re-derive a formula that has a registered owner (CLAUDE.md 3.3, F-047).
  - Behavioural defaults come from the active config or a declared source; a missing key must raise, not fall back to a bare literal (CLAUDE.md 6.5 "NO silent config defaults").
  - Version truth is configs/production/ACTIVE_VERSION (CLAUDE.md 4.0); a script must not hard-code a config version string as if it were the active one.
  - Non-ASCII console output goes through src/utils/console_safe.py (cp1252 consoles) (CLAUDE.md 4).
  - XAUUSD M15 data/mt5/XAUUSD_M15.csv is the standing probe corpus (CLAUDE.md 1.5); the interpreter is venv\Scripts\python.exe.
  - A broad `except Exception` that swallows and continues hides failures (F-105 class); a skipped measurement must be distinguishable from an absent one (F-079, F-083, F-085).
  [scripts.research] (authority: CLAUDE.md 6.5 (Authority Ladder), MEASUREMENT_CONTRACT.md; F-019, F-022, F-025, F-035, F-082, F-083, F-119, F-120)
  - Research authority only: a script result is information, never fusion/production authority (CLAUDE.md 6.5 Authority Ladder).
  - Corpora are read through the Corpus SSOT (corpus_store.load -> AdmittedCorpus); corpus identity is derived from the bytes consumed, not asserted as a hard-coded hash (F-119). Timestamps are canonical UTC; a configured clock identity is required, never inferred (F-120).
  - Outcomes are derived through forward_walk / multi_tp_walk under the governing exit (intrabar_fixed), not read from opportunities.jsonl, which is a DETECTION stream (F-022, F-088).
  - Cost basis is per asset class: the 12bps flat default is the crypto/FX research standard; XAUUSD/METALS uses the measured component cost model (SEM-015) and adverse stop fill (SEM-016) behind default-off gates (F-082). A wrapper must pass the cost basis its contract declares.
  - A sealed measurement contract (MC-*) declares splits, controls and evidence artifacts; a driver that does not execute a declared control/OOS split is a silent gap (F-083).
  - XAUUSD-only probes read data/mt5/XAUUSD_M15.csv; crypto majors are BNB/ETH/BTC/SOL; units: _pct vs fraction and close-relative atr vs price-unit atr*close (FM-074) must not be mixed (F-072, F-111).
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): main
- Called from: (none in repo - entry point or dead code)

CODE (only these functions are under review; STUBS are context only)
### scripts.research.build_rare_zone_context_filter_eval:main  (scripts/research/build_rare_zone_context_filter_eval.py:14-63)
   14| def main() -> int:
   15|     ap = argparse.ArgumentParser()
   16|     ap.add_argument("--csv", default="data/mt5/XAUUSD_M15.csv")
   17|     ap.add_argument("--instrument", default="XAUUSD")
   18|     ap.add_argument("--K", default="1,2,3,5,10")
   19|     ap.add_argument("--out-dir", default="results/zone_maps")
   20|     ap.add_argument("--stem", default="xauusd_phase1_rare_zone_context_filter")
   21|     ap.add_argument("--no-guard-xauusd", action="store_true")
   22|     args = ap.parse_args()
   23| 
   24|     csv_path = args.csv
   25|     if not args.no_guard_xauusd and args.instrument.upper() == "XAUUSD":
   26|         from data_ingestion.xauusd_phase1_candidate import guard_xauusd_csv_path
   27| 
   28|         csv_path = str(guard_xauusd_csv_path(csv_path, "XAUUSD"))
   29| 
   30|     K_values = [int(x.strip()) for x in args.K.split(",") if x.strip()]
   31| 
   32|     from research.zone_mapping.rare_zone_context_filter_eval import (
   33|         context_eval_to_markdown,
   34|         run_from_csv,
   35|     )
   36| 
   37|     print(f"Context-filter eval on {csv_path} K={K_values} …", flush=True)
   38|     ev = run_from_csv(csv_path, instrument=args.instrument, K_values=K_values)
   39|     out = Path(args.out_dir)
   40|     out.mkdir(parents=True, exist_ok=True)
   41|     jp = out / f"{args.stem}.json"
   42|     mp = out / f"{args.stem}.md"
   43|     jp.write_text(json.dumps(ev, indent=2), encoding="utf-8")
   44|     mp.write_text(
   45|         context_eval_to_markdown(
   46|             ev,
   47|             title=f"Rare-zone × CRT context — {args.instrument}",
   48|         ),
   49|         encoding="utf-8",
   50|     )
   51|     print(f"wrote {jp}")
   52|     print(f"wrote {mp}")
   53|     print("context counts:", ev.get("signal_counts_by_crt_context"))
   54|     for K in K_values:
   55|         inter = ev["by_K"][str(K)]["interaction_RANGE_vs_SWEEP"]
   56|         print(
   57|             f"K={K}: ΔP(SWEEP-RANGE)={inter.get('precision_SWEEP_minus_RANGE')} "
   58|             f"ratio={inter.get('precision_ratio_SWEEP_over_RANGE')} "
   59|             f"keep_SWEEP P={inter['filter_keep_SWEEP_only'].get('precision')} "
   60|             f"R={inter['filter_keep_SWEEP_only'].get('recall')} "
   61|             f"retain={inter['filter_keep_SWEEP_only'].get('signal_retention')}"
   62|         )
   63|     return 0
STUBS (callees outside this flow - signature + first docstring line only)
- data_ingestion.xauusd_phase1_candidate:guard_xauusd_csv_path  src/data_ingestion/xauusd_phase1_candidate.py:246  `def guard_xauusd_csv_path(`  - For XAUUSD M15 loads: rewrite to frozen candidate + verify hash/range.
- research.zone_mapping.rare_zone_context_filter_eval:run_from_csv  src/research/zone_mapping/rare_zone_context_filter_eval.py:473  `def run_from_csv(`
- research.zone_mapping.rare_zone_context_filter_eval:context_eval_to_markdown  src/research/zone_mapping/rare_zone_context_filter_eval.py:348  `def context_eval_to_markdown(ev: Mapping[str, Any], *, title: str = "") -> str:`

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

