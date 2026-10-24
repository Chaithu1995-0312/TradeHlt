
============================== PACKET B-0038 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0038 (tier B) - root governance.expansion_integration:ExpansionGovernanceBridge.run
- Intended behaviour (spec):
  [governance.shadow_promotion_gate] (authority: src/governance/shadow_promotion_gate.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - governance/shadow_promotion_gate.py ════════════════════════════════════════════════════════════════════════════ Shadow Promotion Gate
  - Stages a candidate config, runs a shadow backtest, and promotes the candidate to active only if it meets two conditions: 1. Shadow run produced >= min_shadow_trades trades (sample-size guard). 2. Shadow PnL exceeds the baseline PnL.
  - Configuration ───────────── All tunable parameters are read from the governance config section:
  - { "governance": { "min_shadow_trades": 30, ← minimum trades required to consider promoting "shadow_data_csv": "...", ← backtest input data "shadow_output_csv": "...", ← backtest output trades } }
  - The `governance_config` dict is typically the `governance` sub-section of configs/production/v1_multi_2026_03.json.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): ExpansionGovernanceBridge.run -> ExpansionGovernanceBridge._forward_test_configs -> ViabilityFilter.filter_viable -> ViabilityFilter.passes -> ExpansionGovernanceBridge._diff_from_base -> ExpansionGovernanceBridge._stage_candidate -> ExpansionGovernanceBridge._get_shadow_gate -> ShadowPromotionGate.__init__
- Called from: agent.modes.governance_mode:_shadow_stage, governance.orchestrator:GovernanceOrchestrator.__init__

CODE (only these functions are under review; STUBS are context only)
### governance.expansion_integration:ExpansionGovernanceBridge.run  (src/governance/expansion_integration.py:100-227)
  100|     def run(
  101|         self,
  102|         base_config: dict,
  103|         expansion_plan,  # ExpansionPlan dataclass
  104|         train_csv: str,
  105|         forward_csv: str,
  106|     ) -> dict:
  107|         """
  108|         Full pipeline:
  109|           1. Run ExpansionEngine on train_csv → SAFE / BALANCED / AGGRESSIVE configs
  110|           2. Forward-test each tier on forward_csv
  111|           3. Apply viability filter
  112|           4. Hard assertions vs baseline before staging
  113|           5. Stage viable candidates via ShadowPromotionGate.promote_if_superior
  114|           6. Append all outcomes to logs/expansion_history.jsonl
  115|         """
  116|         from src.runtime.backtest_v2 import BacktestRunner
  117| 
  118|         log.info(
  119|             "ExpansionGovernanceBridge: starting run (train=%s forward=%s)",
  120|             train_csv, forward_csv,
  121|         )
  122| 
  123|         # ── Step 1: Expand on training data ───────────────────────────────────
  124|         engine = ExpansionEngine()
  125|         expansion_result = engine.run(base_config, expansion_plan, [train_csv])
  126| 
  127|         baseline_metrics = expansion_result.baseline["metrics"]
  128|         baseline_pnl = baseline_metrics.get("total_pnl", 0.0)
  129|         baseline_dd = baseline_metrics.get("max_drawdown", 0.0)
  130| 
  131|         log.info(
  132|             "Expansion complete: %d tiers, baseline pnl=%.0f dd=%.3f",
  133|             len(expansion_result.configs), baseline_pnl, baseline_dd,
  134|         )
  135| 
  136|         # ── Step 2: Forward-test each tier ────────────────────────────────────
  137|         forward_results = self._forward_test_configs(
  138|             expansion_result.configs, forward_csv, BacktestRunner
  139|         )
  140| 
  141|         # ── Step 3: Viability filter ──────────────────────────────────────────
  142|         viable = ViabilityFilter.filter_viable(forward_results)
  143|         rejected = [r for r in forward_results if r not in viable]
  144| 
  145|         log.info(
  146|             "Viability: %d viable, %d rejected out of %d",
  147|             len(viable), len(rejected), len(forward_results),
  148|         )
  149| 
  150|         # ── Step 4 + 5: Hard assertions + staging ─────────────────────────────
  151|         staged = []
  152|         for candidate in viable:
  153|             patch = self._diff_from_base(candidate["config"], base_config)
  154|             fwd_m = candidate["forward_metrics"]
  155| 
  156|             # Hard assertion: forward pnl must exceed baseline pnl
  157|             if fwd_m["total_pnl"] <= baseline_pnl:
  158|                 log.warning(
  159|                     "Hard assertion failed for tier=%s: fwd_pnl=%.0f <= baseline=%.0f",
  160|                     candidate["name"], fwd_m["total_pnl"], baseline_pnl,
  161|                 )
  162|                 candidate["rejected_reason"] = "hard_assert_pnl"
  163|                 rejected.append(candidate)
  164|                 continue
  165| 
  166|             # Hard assertion: forward drawdown <= baseline_dd * 1.2
  167|             if baseline_dd > 0 and fwd_m["max_drawdown"] > baseline_dd * _MAX_DD_MULTIPLIER:
  168|                 log.warning(
  169|                     "Hard assertion failed for tier=%s: fwd_dd=%.3f > %.3f",
  170|                     candidate["name"], fwd_m["max_drawdown"],
  171|                     baseline_dd * _MAX_DD_MULTIPLIER,
  172|                 )
  173|                 candidate["rejected_reason"] = "hard_assert_drawdown"
  174|                 rejected.append(candidate)
  175|                 continue
  176| 
  177|             # Stage via ShadowPromotionGate
  178|             gate_result = self._stage_candidate(
  179|                 patch=patch,
  180|                 forward_metrics=fwd_m,
  181|                 baseline_pnl=baseline_pnl,
  182|                 n_shadow_trades=fwd_m.get("trades", 0),
  183|             )
  184| 
  185|             entry = {
  186|                 "name": candidate["name"],
  187|                 "patch": patch,
  188|                 "forward_metrics": fwd_m,
  189|                 "gate_result": gate_result,
  190|             }
  191|             staged.append(entry)
  192| 
  193|             # Persist to expansion history
  194|             self._log_history({
  195|                 "ts": datetime.now(timezone.utc).isoformat(),
  196|                 "base_config_version": require(base_config, "version", section_name="governance", consumer="expansion_integration"),
  197|                 "tier": candidate["name"],
  198|                 "patch": patch,
  199|                 "train_metrics": candidate.get("train_metrics", {}),
  200|                 "forward_metrics": fwd_m,
  201|                 "accepted": True,
  202|                 "gate_result": gate_result,
  203|             })
  204| 
  205|         # Persist rejected entries
  206|         for r in rejected:
  207|             self._log_history({
  208|                 "ts": datetime.now(timezone.utc).isoformat(),
  209|                 "base_config_version": require(base_config, "version", section_name="governance", consumer="expansion_integration"),
  210|                 "tier": r.get("name", "unknown"),
  211|                 "patch": self._diff_from_base(r.get("config", {}), base_config),
  212|                 "forward_metrics": r.get("forward_metrics", {}),
  213|                 "accepted": False,
  214|                 "rejected_reason": r.get("rejected_reason", "viability_filter"),
  215|             })
  216| 
  217|         log.info(
  218|             "ExpansionGovernanceBridge: staged=%d rejected=%d",
  219|             len(staged), len(rejected),
  220|         )
  221| 
  222|         return {
  223|             "staged": staged,
  224|             "rejected": rejected,
  225|             "expansion_steps": expansion_result.steps,
  226|             "baseline_metrics": baseline_metrics,
  227|         }

### governance.expansion_integration:ExpansionGovernanceBridge._forward_test_configs  (src/governance/expansion_integration.py:231-276)
  231|     def _forward_test_configs(
  232|         self, configs: list, forward_csv: str, BacktestRunner
  233|     ) -> list:
  234|         """Run BacktestRunner on forward_csv for each tier config."""
  235|         results = []
  236|         for slot in configs:
  237|             name = slot["name"]
  238|             cfg = slot["config"]
  239|             try:
  240|                 runner = BacktestRunner(cfg, csv_path=forward_csv)
  241|                 m = runner.run(forward_csv)
  242|                 fwd_metrics = {
  243|                     "trades": m.trades,
  244|                     "wins": m.wins,
  245|                     "losses": m.losses,
  246|                     "total_pnl": m.total_pnl,
  247|                     "max_drawdown": m.max_drawdown,
  248|                 }
  249|                 if fwd_metrics["trades"] > 0:
  250|                     fwd_metrics["win_rate"] = fwd_metrics["wins"] / fwd_metrics["trades"]
  251|                 else:
  252|                     fwd_metrics["win_rate"] = 0.0
  253|                 results.append({
  254|                     "name": name,
  255|                     "config": cfg,
  256|                     "train_metrics": slot.get("metrics", {}),
  257|                     "forward_metrics": fwd_metrics,
  258|                 })
  259|                 log.info(
  260|                     "ForwardTest tier=%s trades=%d pnl=%.0f dd=%.3f",
  261|                     name, fwd_metrics["trades"], fwd_metrics["total_pnl"],
  262|                     fwd_metrics["max_drawdown"],
  263|                 )
  264|             except Exception as exc:
  265|                 log.warning("ForwardTest failed for tier=%s: %s", name, exc)
  266|                 results.append({
  267|                     "name": name,
  268|                     "config": cfg,
  269|                     "train_metrics": slot.get("metrics", {}),
  270|                     "forward_metrics": {
  271|                         "trades": 0, "total_pnl": 0.0, "max_drawdown": 1.0,
  272|                         "wins": 0, "losses": 0, "win_rate": 0.0,
  273|                     },
  274|                     "rejected_reason": "backtest_exception: {}".format(exc),
  275|                 })
  276|         return results

### governance.expansion_integration:ViabilityFilter.filter_viable  (src/governance/expansion_integration.py:59-70)
   59|     def filter_viable(forward_results: list) -> list:
   60|         viable = []
   61|         for r in forward_results:
   62|             ok, reason = ViabilityFilter.passes(r["forward_metrics"])
   63|             if ok:
   64|                 viable.append(r)
   65|             else:
   66|                 log.info(
   67|                     "ViabilityFilter: rejected tier=%s reason=%s",
   68|                     r.get("name", "?"), reason,
   69|                 )
   70|         return viable

### governance.expansion_integration:ViabilityFilter.passes  (src/governance/expansion_integration.py:45-56)
   45|     def passes(metrics: dict) -> tuple:
   46|         trades = metrics.get("trades", 0)
   47|         pnl = metrics.get("total_pnl", 0.0)
   48|         dd = metrics.get("max_drawdown", 0.0)
   49| 
   50|         if pnl <= 0:
   51|             return False, "pnl_not_positive ({:.0f})".format(pnl)
   52|         if dd >= _MAX_DRAWDOWN:
   53|             return False, "drawdown_too_high ({:.3f} >= {})".format(dd, _MAX_DRAWDOWN)
   54|         if trades < _MIN_TRADES:
   55|             return False, "insufficient_trades ({} < {})".format(trades, _MIN_TRADES)
   56|         return True, ""

### governance.expansion_integration:ExpansionGovernanceBridge._diff_from_base  (src/governance/expansion_integration.py:278-287)
  278|     def _diff_from_base(self, new_config: dict, base_config: dict) -> dict:
  279|         """Generate minimal diff: {param: {old: v, new: v}} for changed keys only."""
  280|         diff = {}
  281|         all_keys = set(new_config.keys()) | set(base_config.keys())
  282|         for k in all_keys:
  283|             old_val = base_config.get(k)
  284|             new_val = new_config.get(k)
  285|             if old_val != new_val:
  286|                 diff[k] = {"old": old_val, "new": new_val}
  287|         return diff

### governance.expansion_integration:ExpansionGovernanceBridge._stage_candidate  (src/governance/expansion_integration.py:289-311)
  289|     def _stage_candidate(
  290|         self,
  291|         patch: dict,
  292|         forward_metrics: dict,
  293|         baseline_pnl: float,
  294|         n_shadow_trades: int,
  295|     ) -> dict:
  296|         """Stage candidate via ShadowPromotionGate.promote_if_superior."""
  297|         gate = self._get_shadow_gate()
  298|         try:
  299|             result = gate.promote_if_superior(
  300|                 baseline_pnl=baseline_pnl,
  301|                 shadow_pnl=forward_metrics.get("total_pnl", 0.0),
  302|                 n_shadow_trades=n_shadow_trades,
  303|             )
  304|             log.info(
  305|                 "ShadowGate: promoted=%s reason=%s",
  306|                 result.get("promoted"), result.get("reason"),
  307|             )
  308|             return result
  309|         except Exception as exc:
  310|             log.warning("ShadowGate staging failed: %s", exc)
  311|             return {"promoted": False, "reason": "gate_error: {}".format(exc)}

### governance.expansion_integration:ExpansionGovernanceBridge._get_shadow_gate  (src/governance/expansion_integration.py:313-318)
  313|     def _get_shadow_gate(self):
  314|         """Lazy-load ShadowPromotionGate (avoids import cycle in tests)."""
  315|         if self._shadow_gate is not None:
  316|             return self._shadow_gate
  317|         from src.governance.shadow_promotion_gate import ShadowPromotionGate
  318|         return ShadowPromotionGate()

### governance.shadow_promotion_gate:ShadowPromotionGate.__init__  (src/governance/shadow_promotion_gate.py:55-90)
   55|     def __init__(
   56|         self,
   57|         active_config_path: str = "configs/production/v1_multi_2026_03.json",
   58|         governance_config: Optional[dict] = None,
   59|     ) -> None:
   60|         """
   61|         Parameters
   62|         ----------
   63|         active_config_path : path to the production config JSON file.
   64|         governance_config  : dict from the 'governance' section of production config.
   65|                              If None, values are read from active_config_path directly.
   66|                              Falls back to hardcoded defaults when neither supplies a value.
   67| 
   68|         Raises
   69|         ------
   70|         ValueError
   71|             If min_shadow_trades is not a positive integer.
   72|         """
   73|         self.active_config_path = Path(active_config_path)
   74|         self.candidate_path     = Path("configs/production/candidate.json")
   75|         self.backtest_script    = "runtime/backtest_bitnet.py"
   76| 
   77|         # Load governance section from config file if not injected
   78|         if governance_config is None:
   79|             governance_config = self._load_governance_config()
   80| 
   81|         self.min_shadow_trades: int = self._validate_min_shadow_trades(
   82|             require(governance_config, "min_shadow_trades", section_name="governance", consumer="shadow_promotion_gate")
   83|         )
   84|         self.data_csv    = str(require(governance_config, "shadow_data_csv", section_name="governance", consumer="shadow_promotion_gate"))
   85|         self.output_csv  = str(require(governance_config, "shadow_output_csv", section_name="governance", consumer="shadow_promotion_gate"))
   86| 
   87|         log.info(
   88|             "ShadowPromotionGate initialised: min_shadow_trades=%d data=%s output=%s",
   89|             self.min_shadow_trades, self.data_csv, self.output_csv,
   90|         )
STUBS (callees outside this flow - signature + first docstring line only)
- expansion.expansion_engine:ExpansionEngine.__init__  src/expansion/expansion_engine.py:38  `def __init__(self, config: dict = None, target_multiplier: float = 2.0):`
- governance.expansion_integration:ExpansionGovernanceBridge._log_history  src/governance/expansion_integration.py:320  `def _log_history(self, entry: dict) -> None:`  - Append one entry to logs/expansion_history.jsonl.
- config_layer.strict_config:require  src/config_layer/strict_config.py:90  `def require(`  - Return ``section[key]``; raise ``ConfigKeyMissingError`` if the key is absent.
- runtime.backtest_v2:BacktestRunner.__init__  src/runtime/backtest_v2.py:2388  `def __init__(self, bt_config: BacktestConfig, csv_path: str = None,`  - skip_features=True  — REFUSED since EPIC-84 A3b: the CRT engine reads three canonical
- governance.shadow_promotion_gate:ShadowPromotionGate.promote_if_superior  src/governance/shadow_promotion_gate.py:187  `def promote_if_superior(`  - Promote the candidate config if it passes both gates:
- governance.shadow_promotion_gate:ShadowPromotionGate._load_governance_config  src/governance/shadow_promotion_gate.py:94  `def _load_governance_config(self) -> dict:`  - Read the governance sub-section from the active production config.
- governance.shadow_promotion_gate:ShadowPromotionGate._validate_min_shadow_trades  src/governance/shadow_promotion_gate.py:114  `def _validate_min_shadow_trades(value) -> int:`  - Validate and coerce min_shadow_trades.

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


============================== PACKET B-0039 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0039 (tier B) - root governance.findings_export:export
- Intended behaviour (spec):
  [governance.findings_export] (authority: src/governance/findings_export.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - Findings export — GENERATED machine-readable derived view of docs/current-findings.md.
  - Parses the living findings doc into one JSON record per finding for LLM/tool consumption (``data/findings.jsonl``). This is a **derived view** under CLAUDE.md §6.2: the markdown doc stays the single authoritative conclusions store; the JSONL is regenerated, never hand-edited (the §6.2 rule-1/rule-5 defense against truth duplication — same discipline as the Portable Mind ``context/*.md``, machine-consumer flavor).
  - Grammar is reused, not reinvented (CLAUDE.md §3.1): the block regexes mirror ``tests/test_current_findings.py`` (``### F-NNN`` headers, ``- Field:`` lines, section split on ``## Findings`` / ``## Funding Ledger`` / ``## Terminal``) — the same grammar ``governance.framework_registry.valid_finding_ids`` trusts. Values are copied verbatim; the only normalization is the em-dash placeholder ``—`` → ``None``.
  - Deterministic by construction: no timestamps are generated (the meta line is static), records follow doc order, and ``json.dumps(..., sort_keys=True)`` pins key order — rendering twice is byte-identical (proved by ``tests/test_findings_export.py``).
  - CLI: ``python scripts/governance/export_findings.py`` (regenerate) / ``--check`` (print only). Schema doc: ``docs/reference/schemas.md §9.5``.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): export -> parse_findings -> _section -> _blocks -> _field -> render
- Called from: scripts.governance.export_findings:main

CODE (only these functions are under review; STUBS are context only)
### governance.findings_export:export  (src/governance/findings_export.py:123-128)
  123| def export(doc: Path = _FINDINGS_DOC, out: Path = DEFAULT_OUT) -> int:
  124|     """Parse + write the derived view. Returns the finding count."""
  125|     records = parse_findings(doc)
  126|     out.parent.mkdir(parents=True, exist_ok=True)
  127|     out.write_text(render(records), encoding="utf-8")
  128|     return len(records)

### governance.findings_export:parse_findings  (src/governance/findings_export.py:99-113)
   99| def parse_findings(doc: Path = _FINDINGS_DOC) -> list[dict]:
  100|     """All finding records in doc order: '## Findings' section, then '## Terminal'."""
  101|     text = doc.read_text(encoding="utf-8")
  102|     findings_body = _section(text, "## Findings", "## Funding Ledger", "## Terminal")
  103|     terminal_body = _section(text, "## Terminal")
  104|     records: list[dict] = []
  105|     for in_terminal_section, body in ((False, findings_body), (True, terminal_body)):
  106|         for fid, title, block in _blocks(body):
  107|             rec: dict = {"kind": "finding", "id": fid, "title": title}
  108|             for doc_name, key in _FIELDS:
  109|                 rec[key] = _field(block, doc_name)
  110|             rec["evidence_paths"] = [m.group(1) for m in _EVIDENCE_PATH_RE.finditer(block)]
  111|             rec["terminal"] = in_terminal_section or rec["status"] in _TERMINAL_STATUS
  112|             records.append(rec)
  113|     return records

### governance.findings_export:_section  (src/governance/findings_export.py:79-86)
   79| def _section(text: str, start_heading: str, *stop_headings: str) -> str:
   80|     """One '## ' section of the doc (mirrors the test helper)."""
   81|     start = text.find(start_heading)
   82|     if start == -1:
   83|         return ""
   84|     ends = [text.find(h, start + len(start_heading)) for h in stop_headings]
   85|     ends = [e for e in ends if e != -1]
   86|     return text[start : min(ends)] if ends else text[start:]

### governance.findings_export:_blocks  (src/governance/findings_export.py:89-96)
   89| def _blocks(body: str) -> list[tuple[str, str, str]]:
   90|     """[(F-id, title, block_text)] in doc order for one section body."""
   91|     headers = list(_HEADER_RE.finditer(body))
   92|     out: list[tuple[str, str, str]] = []
   93|     for i, h in enumerate(headers):
   94|         end = headers[i + 1].start() if i + 1 < len(headers) else len(body)
   95|         out.append((h.group(1), (h.group(2) or "").strip(), body[h.start() : end]))
   96|     return out

### governance.findings_export:_field  (src/governance/findings_export.py:70-76)
   70| def _field(block: str, name: str) -> str | None:
   71|     """Extract a '- <name>: <value>' field verbatim; em-dash placeholder -> None."""
   72|     m = re.search(rf"^- {re.escape(name)}:\s*(.*)$", block, re.MULTILINE)
   73|     if m is None:
   74|         return None
   75|     value = m.group(1).strip()
   76|     return None if value in ("", _EMDASH) else value
TRIVIAL (omitted, <= 4 lines): render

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


============================== PACKET B-0040 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0040 (tier B) - root governance.framework_registry:ValidationError.__str__
- Intended behaviour (spec):
  [governance.framework_registry] (authority: src/governance/framework_registry.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - FrameworkRegistry — queryable, append-only map of the trading-system architecture.
  - Every component (kernel / domain / style / strategy / implementation / intent / risk / execution / component) is one JSONL line at ``data/framework_registry.jsonl``, linked to its code evidence, parent/children, and research findings (``docs/current-findings.md``).
  - Schema + contract: ``docs/reference/framework_registry_schema.md``. Enforced by ``tests/test_framework_registry.py``. CI gate: ``python scripts/governance/query_registry.py --validate``.
  - Design notes (reuse, don't reinvent — CLAUDE.md §3.1): - persistence via ``src/utils/jsonl_writer`` (the canonical append-only helper); - evidence validation mirrors ``tests/test_doc_citations.py`` (±30-line symbol-drift window); - finding validation mirrors ``tests/test_current_findings.py`` (``### F-NNN`` block regex).
  - Append-only (§6.2 rule 4): a status change is a NEW line with a new ``last_validated``; prior lines are never mutated. ``load()`` keeps the latest line per ``id``.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): ValidationError.__str__ -> FrameworkRegistry.__init__ [i] -> FrameworkRegistry.load [i] -> FrameworkRegistry.records [i] -> FrameworkRegistry.filter [i] -> FrameworkRegistry.get [i] -> FrameworkRegistry.get_tree [i] -> FrameworkRegistry.find_by_finding [i]
- Called from: scripts.governance.framework_gap_audit:main, scripts.governance.framework_registry_report:_tree, scripts.governance.framework_registry_report:main, scripts.governance.query_registry:_print_tree, scripts.governance.query_registry:main

CODE (only these functions are under review; STUBS are context only)
### governance.framework_registry:FrameworkRegistry.load  (src/governance/framework_registry.py:108-119)
  108|     def load(self, path: "Path | str | None" = None) -> int:
  109|         """Load JSONL, keeping the latest line per id. Returns the unique-id count."""
  110|         if path is not None:
  111|             self.path = Path(path)
  112|         if self.path is None:
  113|             raise ValueError("FrameworkRegistry.load: no path given")
  114|         self._records = {}
  115|         for rec in read_jsonl(self.path):  # later lines override earlier (append-only)
  116|             rid = rec.get("id")
  117|             if rid:
  118|                 self._records[rid] = rec
  119|         return len(self._records)

### governance.framework_registry:FrameworkRegistry.filter  (src/governance/framework_registry.py:125-141)
  125|     def filter(
  126|         self,
  127|         type: Optional[str] = None,
  128|         level: Optional[int] = None,
  129|         status: Optional[str] = None,
  130|         parent: Optional[str] = None,
  131|     ) -> list[dict]:
  132|         out = self.records
  133|         if type is not None:
  134|             out = [r for r in out if r.get("type") == type]
  135|         if level is not None:
  136|             out = [r for r in out if r.get("level") == level]
  137|         if status is not None:
  138|             out = [r for r in out if r.get("status") == status]
  139|         if parent is not None:
  140|             out = [r for r in out if r.get("parent") == parent]
  141|         return sorted(out, key=lambda r: r.get("id", ""))

### governance.framework_registry:FrameworkRegistry.get_tree  (src/governance/framework_registry.py:148-161)
  148|     def get_tree(self, root_id: str) -> dict:
  149|         """Recursively build a parent→children nested tree (cycle-safe)."""
  150|         def _build(cid: str, seen: frozenset[str]) -> dict:
  151|             rec = dict(self._records.get(cid, {"id": cid, "missing": True}))
  152|             if cid in seen:
  153|                 rec["_cycle"] = True
  154|                 rec["children"] = []
  155|                 return rec
  156|             seen = seen | {cid}
  157|             kids = self._records.get(cid, {}).get("children", []) or []
  158|             rec["children"] = [_build(k, seen) for k in kids]
  159|             return rec
  160| 
  161|         return _build(root_id, frozenset())
STUBS (callees outside this flow - signature + first docstring line only)
- utils.jsonl_writer:read_jsonl  src/utils/jsonl_writer.py:37  `def read_jsonl(path: "Path | str") -> list[dict]:`  - Read all well-formed JSON lines from *path*. Missing file -> []. Skips blank/corrupt lines.
TRIVIAL (omitted, <= 4 lines): ValidationError.__str__, FrameworkRegistry.__init__, FrameworkRegistry.records, FrameworkRegistry.get, FrameworkRegistry.find_by_finding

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


============================== PACKET B-0041 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0041 (tier B) - root governance.framework_registry:FrameworkRegistry.get_orphaned
- Intended behaviour (spec):
  [governance.framework_registry] (authority: src/governance/framework_registry.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - FrameworkRegistry — queryable, append-only map of the trading-system architecture.
  - Every component (kernel / domain / style / strategy / implementation / intent / risk / execution / component) is one JSONL line at ``data/framework_registry.jsonl``, linked to its code evidence, parent/children, and research findings (``docs/current-findings.md``).
  - Schema + contract: ``docs/reference/framework_registry_schema.md``. Enforced by ``tests/test_framework_registry.py``. CI gate: ``python scripts/governance/query_registry.py --validate``.
  - Design notes (reuse, don't reinvent — CLAUDE.md §3.1): - persistence via ``src/utils/jsonl_writer`` (the canonical append-only helper); - evidence validation mirrors ``tests/test_doc_citations.py`` (±30-line symbol-drift window); - finding validation mirrors ``tests/test_current_findings.py`` (``### F-NNN`` block regex).
  - Append-only (§6.2 rule 4): a status change is a NEW line with a new ``last_validated``; prior lines are never mutated. ``load()`` keeps the latest line per ``id``.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): FrameworkRegistry.get_orphaned -> FrameworkRegistry.summary [i] -> FrameworkRegistry.append [i] -> FrameworkRegistry.validate_record -> FrameworkRegistry.to_dataframe [i] -> FrameworkRegistry.dump [i]
- Called from: scripts.governance.framework_registry_report:_orphan_report, scripts.governance.query_registry:main

CODE (only these functions are under review; STUBS are context only)
### governance.framework_registry:FrameworkRegistry.get_orphaned  (src/governance/framework_registry.py:169-181)
  169|     def get_orphaned(self) -> list[dict]:
  170|         """STRUCTURAL orphans: no parent AND no children (disconnected from the tree).
  171| 
  172|         Distinct from ``status == "orphaned"`` (runtime wiring, F-006/F-013).
  173|         """
  174|         return sorted(
  175|             (
  176|                 r
  177|                 for r in self.records
  178|                 if not r.get("parent") and not (r.get("children") or [])
  179|             ),
  180|             key=lambda r: r.get("id", ""),
  181|         )

### governance.framework_registry:FrameworkRegistry.summary  (src/governance/framework_registry.py:183-196)
  183|     def summary(self) -> dict:
  184|         """Counts per type, level, and status."""
  185|         def _tally(key: str) -> dict:
  186|             out: dict = {}
  187|             for r in self.records:
  188|                 out[r.get(key)] = out.get(r.get(key), 0) + 1
  189|             return dict(sorted(out.items(), key=lambda kv: str(kv[0])))
  190| 
  191|         return {
  192|             "total": len(self._records),
  193|             "by_type": _tally("type"),
  194|             "by_level": _tally("level"),
  195|             "by_status": _tally("status"),
  196|         }

### governance.framework_registry:FrameworkRegistry.append  (src/governance/framework_registry.py:262-268)
  262|     def append(self, record: dict) -> None:
  263|         """Append one validated line (append-only), updating the in-memory view."""
  264|         self.validate_record(record)
  265|         if self.path is None:
  266|             raise ValueError("FrameworkRegistry.append: no path set (call load() or pass path=)")
  267|         append_jsonl(self.path, record)
  268|         self._records[record["id"]] = record

### governance.framework_registry:FrameworkRegistry.validate_record  (src/governance/framework_registry.py:279-305)
  279|     def validate_record(record: dict) -> None:
  280|         """Raise ValueError on any schema / enum / level-binding violation."""
  281|         missing = [f for f in _REQUIRED_FIELDS if f not in record]
  282|         if missing:
  283|             raise ValueError(f"record {record.get('id')!r} missing fields: {missing}")
  284|         rid = record["id"]
  285|         if not isinstance(rid, str) or not rid:
  286|             raise ValueError(f"record id must be a non-empty string, got {rid!r}")
  287|         if record["type"] not in TYPE_ENUM:
  288|             raise ValueError(f"{rid}: type {record['type']!r} not in {sorted(TYPE_ENUM)}")
  289|         if record["status"] not in STATUS_ENUM:
  290|             raise ValueError(f"{rid}: status {record['status']!r} not in {sorted(STATUS_ENUM)}")
  291|         level = record["level"]
  292|         if level not in range(0, 7):
  293|             raise ValueError(f"{rid}: level {level!r} not in 0..6")
  294|         bound = _TYPE_LEVEL.get(record["type"])
  295|         if bound is not None and level != bound:
  296|             raise ValueError(f"{rid}: type {record['type']!r} requires level {bound}, got {level}")
  297|         for ev in record["evidence"]:
  298|             if not isinstance(ev, dict) or "path" not in ev:
  299|                 raise ValueError(f"{rid}: evidence entry missing 'path': {ev!r}")
  300|             et = ev.get("type")
  301|             if et not in EVIDENCE_TYPE_ENUM:
  302|                 raise ValueError(f"{rid}: evidence type {et!r} not in {sorted(EVIDENCE_TYPE_ENUM)}")
  303|         for list_field in ("children", "findings", "tests"):
  304|             if not isinstance(record[list_field], list):
  305|                 raise ValueError(f"{rid}: {list_field} must be a list")

### governance.framework_registry:FrameworkRegistry.dump  (src/governance/framework_registry.py:308-327)
  308|     def dump(path: "Path | str", records: list[dict]) -> int:
  309|         """Validate + write all records deterministically (overwrite, sorted by id).
  310| 
  311|         Used by the seed script. Byte-stable across reruns (no timestamps generated here).
  312|         """
  313|         import json
  314| 
  315|         seen: set[str] = set()
  316|         for rec in records:
  317|             FrameworkRegistry.validate_record(rec)
  318|             if rec["id"] in seen:
  319|                 raise ValueError(f"duplicate id in seed set: {rec['id']}")
  320|             seen.add(rec["id"])
  321|         p = Path(path)
  322|         p.parent.mkdir(parents=True, exist_ok=True)
  323|         ordered = sorted(records, key=lambda r: r["id"])
  324|         with p.open("w", encoding="utf-8") as fh:
  325|             for rec in ordered:
  326|                 fh.write(json.dumps(rec, ensure_ascii=False, sort_keys=True) + "\n")
  327|         return len(ordered)
STUBS (callees outside this flow - signature + first docstring line only)
- utils.jsonl_writer:append_jsonl  src/utils/jsonl_writer.py:23  `def append_jsonl(path: "Path | str", record: dict, *, fail_silent: bool = False) -> None:`  - Append one JSON record as a line to *path* (creating parent dirs).
TRIVIAL (omitted, <= 4 lines): FrameworkRegistry.to_dataframe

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


============================== PACKET B-0042 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0042 (tier B) - root governance.framework_registry:FrameworkRegistry.validate_all
- Intended behaviour (spec):
  [governance.framework_registry] (authority: src/governance/framework_registry.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - FrameworkRegistry — queryable, append-only map of the trading-system architecture.
  - Every component (kernel / domain / style / strategy / implementation / intent / risk / execution / component) is one JSONL line at ``data/framework_registry.jsonl``, linked to its code evidence, parent/children, and research findings (``docs/current-findings.md``).
  - Schema + contract: ``docs/reference/framework_registry_schema.md``. Enforced by ``tests/test_framework_registry.py``. CI gate: ``python scripts/governance/query_registry.py --validate``.
  - Design notes (reuse, don't reinvent — CLAUDE.md §3.1): - persistence via ``src/utils/jsonl_writer`` (the canonical append-only helper); - evidence validation mirrors ``tests/test_doc_citations.py`` (±30-line symbol-drift window); - finding validation mirrors ``tests/test_current_findings.py`` (``### F-NNN`` block regex).
  - Append-only (§6.2 rule 4): a status change is a NEW line with a new ``last_validated``; prior lines are never mutated. ``load()`` keeps the latest line per ``id``.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): FrameworkRegistry.validate_all -> FrameworkRegistry.validate_evidence -> _resolve -> FrameworkRegistry.validate_findings -> valid_finding_ids -> FrameworkRegistry.validate_links
- Called from: governance.hypothesis_registry:HypothesisRegistry.validate_findings, governance.semantic_grounding:SemanticGrounder.finding_ids, governance.semantic_os:SemanticOSRegistry.validate_fk_resolution, governance.semantic_os:foreign_id_namespace, scripts.governance.framework_registry_report:_evidence_health

CODE (only these functions are under review; STUBS are context only)
### governance.framework_registry:FrameworkRegistry.validate_evidence  (src/governance/framework_registry.py:200-232)
  200|     def validate_evidence(self) -> list[ValidationError]:
  201|         """Every evidence path resolves; code-evidence symbol sits within ±30 lines of line."""
  202|         errors: list[ValidationError] = []
  203|         for r in self.records:
  204|             for ev in r.get("evidence") or []:
  205|                 path_str = ev.get("path", "")
  206|                 matches = _resolve(path_str)
  207|                 if not matches:
  208|                     errors.append(ValidationError(r["id"], "evidence", f"path not found: {path_str}"))
  209|                     continue
  210|                 if len(matches) > 1:
  211|                     errors.append(
  212|                         ValidationError(r["id"], "evidence", f"ambiguous path {path_str}: {[str(m) for m in matches]}")
  213|                     )
  214|                     continue
  215|                 if ev.get("type") != "code":
  216|                     continue  # config/doc/test/finding: existence only
  217|                 symbol = ev.get("symbol")
  218|                 line = ev.get("line")
  219|                 if not symbol or line is None:
  220|                     continue  # code evidence without a precise anchor — existence is enough
  221|                 lines = matches[0].read_text(encoding="utf-8").splitlines()
  222|                 if symbol not in "\n".join(lines):
  223|                     errors.append(ValidationError(r["id"], "evidence", f"symbol {symbol!r} absent from {matches[0]}"))
  224|                     continue
  225|                 lo = max(0, line - 1 - _DRIFT_WINDOW)
  226|                 hi = min(len(lines), line - 1 + _DRIFT_WINDOW + 1)
  227|                 if not any(symbol in lines[k] for k in range(lo, hi)):
  228|                     found = [k + 1 for k, ln in enumerate(lines) if symbol in ln]
  229|                     errors.append(
  230|                         ValidationError(r["id"], "evidence", f"{symbol!r} drifted >±{_DRIFT_WINDOW} from line {line} (at {found})")
  231|                     )
  232|         return errors

### governance.framework_registry:_resolve  (src/governance/framework_registry.py:88-96)
   88| def _resolve(path_str: str) -> list[Path]:
   89|     """Resolve a path: full repo-relative path, else unique basename under src/tests/scripts."""
   90|     if "/" in path_str or "\\" in path_str:
   91|         p = Path(path_str)
   92|         return [p] if p.exists() else []
   93|     hits: list[Path] = []
   94|     for root in _SEARCH_ROOTS:
   95|         hits.extend(Path(root).rglob(path_str))
   96|     return sorted(set(hits))

### governance.framework_registry:FrameworkRegistry.validate_findings  (src/governance/framework_registry.py:234-242)
  234|     def validate_findings(self, findings_doc: "Path | str" = _FINDINGS_DOC) -> list[ValidationError]:
  235|         """Every findings[] id exists in docs/current-findings.md."""
  236|         known = valid_finding_ids(findings_doc)
  237|         errors: list[ValidationError] = []
  238|         for r in self.records:
  239|             for fid in r.get("findings") or []:
  240|                 if fid not in known:
  241|                     errors.append(ValidationError(r["id"], "finding", f"unknown finding {fid}"))
  242|         return errors

### governance.framework_registry:valid_finding_ids  (src/governance/framework_registry.py:80-85)
   80| def valid_finding_ids(findings_doc: "Path | str" = _FINDINGS_DOC) -> set[str]:
   81|     """All F-NNN ids declared in the living findings doc (terminal included; existence only)."""
   82|     p = Path(findings_doc)
   83|     if not p.exists():
   84|         return set()
   85|     return set(_FINDING_HEADER_RE.findall(p.read_text(encoding="utf-8")))

### governance.framework_registry:FrameworkRegistry.validate_links  (src/governance/framework_registry.py:244-255)
  244|     def validate_links(self) -> list[ValidationError]:
  245|         """No dangling parent / children ids."""
  246|         ids = set(self._records)
  247|         errors: list[ValidationError] = []
  248|         for r in self.records:
  249|             parent = r.get("parent")
  250|             if parent and parent not in ids:
  251|                 errors.append(ValidationError(r["id"], "parent", f"dangling parent {parent}"))
  252|             for child in r.get("children") or []:
  253|                 if child not in ids:
  254|                     errors.append(ValidationError(r["id"], "child", f"dangling child {child}"))
  255|         return errors
TRIVIAL (omitted, <= 4 lines): FrameworkRegistry.validate_all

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


============================== PACKET B-0043 ==============================

Act as a strict senior engineer doing a SEMANTIC review (logic and intent, not style or formatting).

CONTEXT
- Project: Tradelatest: Python quantitative trading system - M15 OHLCV candles -> CRT state machine + feature pipeline -> 4-engine fusion -> ExecutionPlanner -> UltronRiskGate; research, governance and agent layers on top. File-backed, no database.
- Flow under review: B-0043 (tier B) - root governance.hypothesis_registry:HypothesisRegistry.__init__
- Intended behaviour (spec):
  [governance.hypothesis_registry] (authority: src/governance/hypothesis_registry.py module docstring (verbatim excerpt; auto-extracted, nothing added))
  - HypothesisRegistry — queryable, append-only registry of research hypotheses (H-ids).
  - One JSONL line per hypothesis at ``data/hypothesis_registry.jsonl``, linking each falsifiable statement to its findings (``docs/current-findings.md``), the ``active_models.yaml`` models it speaks about, its in-code twins (research ``HYPOTHESIS_REGISTRY``), and pre-registration docs. Sibling of ``governance.framework_registry`` — same persistence (``utils.jsonl_writer``), same seed-script committed-truth pattern (``scripts/governance/seed_hypothesis_registry.py``), same append-only discipline (§6.2 rule 4: a status flip is a NEW line; ``load()`` keeps latest per id).
  - Authority (CLAUDE.md §6.5 Authority Ladder — non-negotiable): every record's ``authority`` is the pinned literal ``"research"``. ``status: validated`` is a *research* verdict only; this registry defines NO promotion thresholds — the only promotion path remains the M4 ``QualificationGate`` (``src/research/qualification.py``) → ``ConfigValidator`` → ``PromotionManager``. ``validate_record`` rejects unknown keys so authority-granting fields (``promotion_requirements``, ``min_delta_g001``, …) can never enter the schema.
  - Schema doc: ``docs/reference/schemas.md §9.6``. Enforced by ``tests/test_hypothesis_registry.py``. CI gate: ``python scripts/governance/query_hypotheses.py --validate``.
- Call chain (from call graph; [i] = inferred edge, unique method name, unproven): HypothesisRegistry.__init__ -> HypothesisRegistry.load [i] -> HypothesisRegistry.records [i] -> HypothesisRegistry.get [i] -> HypothesisRegistry.filter [i] -> HypothesisRegistry.summary [i] -> HypothesisRegistry.validate_models [i]
- Called from: scripts.governance.query_hypotheses:main, scripts.research.run_h_msip_001:update_hypothesis_seed_status

CODE (only these functions are under review; STUBS are context only)
### governance.hypothesis_registry:HypothesisRegistry.load  (src/governance/hypothesis_registry.py:53-63)
   53|     def load(self, path: "Path | str | None" = None) -> int:
   54|         if path is not None:
   55|             self.path = Path(path)
   56|         if self.path is None:
   57|             raise ValueError("HypothesisRegistry.load: no path given")
   58|         self._records = {}
   59|         for rec in read_jsonl(self.path):  # later lines override earlier (append-only)
   60|             hid = rec.get("id")
   61|             if hid:
   62|                 self._records[hid] = rec
   63|         return len(self._records)

### governance.hypothesis_registry:HypothesisRegistry.filter  (src/governance/hypothesis_registry.py:74-90)
   74|     def filter(
   75|         self,
   76|         status: Optional[str] = None,
   77|         model: Optional[str] = None,
   78|         finding: Optional[str] = None,
   79|         family: Optional[str] = None,
   80|     ) -> list[dict]:
   81|         out = self.records
   82|         if status is not None:
   83|             out = [r for r in out if r.get("status") == status]
   84|         if model is not None:
   85|             out = [r for r in out if model in (r.get("models") or [])]
   86|         if finding is not None:
   87|             out = [r for r in out if finding in (r.get("findings") or [])]
   88|         if family is not None:
   89|             out = [r for r in out if r.get("family") == family]
   90|         return sorted(out, key=lambda r: r.get("id", ""))

### governance.hypothesis_registry:HypothesisRegistry.summary  (src/governance/hypothesis_registry.py:92-99)
   92|     def summary(self) -> dict:
   93|         def _tally(key: str) -> dict:
   94|             out: dict = {}
   95|             for r in self.records:
   96|                 out[r.get(key)] = out.get(r.get(key), 0) + 1
   97|             return dict(sorted(out.items(), key=lambda kv: str(kv[0])))
   98| 
   99|         return {"total": len(self._records), "by_status": _tally("status"), "by_family": _tally("family")}

### governance.hypothesis_registry:HypothesisRegistry.validate_models  (src/governance/hypothesis_registry.py:113-120)
  113|     def validate_models(self, known_models: set[str]) -> list[ValidationError]:
  114|         """Every models[] entry is a known active_models.yaml model key (caller supplies the set)."""
  115|         errors: list[ValidationError] = []
  116|         for r in self.records:
  117|             for m in r.get("models") or []:
  118|                 if m not in known_models:
  119|                     errors.append(ValidationError(r["id"], "model", f"unknown model {m}"))
  120|         return errors
STUBS (callees outside this flow - signature + first docstring line only)
- utils.jsonl_writer:read_jsonl  src/utils/jsonl_writer.py:37  `def read_jsonl(path: "Path | str") -> list[dict]:`  - Read all well-formed JSON lines from *path*. Missing file -> []. Skips blank/corrupt lines.
TRIVIAL (omitted, <= 4 lines): HypothesisRegistry.__init__, HypothesisRegistry.records, HypothesisRegistry.get

UNRESOLVED CALLS (the call graph could not resolve these; list under "Need to see" if they matter):
governance.framework_registry.ValidationError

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

